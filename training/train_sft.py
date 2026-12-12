"""把 Harbor ATIF 轨迹转换为对话式 SFT JSONL。"""

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit


ROLES = {"system": "system", "user": "user", "agent": "assistant"}


class MediaInTextDataset(ValueError):
    """轨迹包含纯文本训练无法读取的观测。"""


class MissingReplayAlignment(ValueError):
    """试验尚未生成逐步回放对齐报告。"""


def _content(value, trajectory_path, *, text_only):
    if isinstance(value, str):
        return value if text_only else [{"type": "text", "text": value}]

    parts = []
    for part in value:
        kind = part["type"]
        if kind == "text":
            parts.append({"type": "text", "text": part["text"]})
            continue
        if kind not in {"image", "audio"}:
            raise ValueError(f"不支持的内容类型 {kind!r}")
        if text_only:
            raise MediaInTextDataset

        reference = part["source"]["path"]
        if urlsplit(reference).scheme in {"http", "https"}:
            parts.append({"type": kind, "url": reference})
        else:
            path = (trajectory_path.parent / reference).resolve()
            if not path.is_file():
                raise ValueError(f"缺少媒体文件 {path}")
            parts.append({"type": kind, "path": str(path)})

    if text_only:
        return "\n".join(part["text"] for part in parts)
    return parts


def trajectory_to_sft(trajectory, trajectory_path, *, text_only=False, drop_codex_context=False):
    """将一条 ATIF 主轨迹转换为一条 messages 样本。"""
    version = trajectory["schema_version"]
    if not re.fullmatch(r"ATIF-v1\.[0-8]", version):
        raise ValueError(f"不支持的 ATIF 版本 {version!r}")

    agent = trajectory["agent"]
    clean_codex = drop_codex_context and agent["name"] == "codex"
    messages = []
    has_user = False
    has_target = False
    for step in trajectory["steps"]:
        role = ROLES[step["source"]]
        if step.get("is_copied_context") or (
            role == "assistant" and step.get("llm_call_count") == 0
        ):
            continue

        value = step["message"]
        if clean_codex and not has_user:
            if role == "system":
                continue
            if role == "user" and isinstance(value, str) and (
                value.strip().startswith("<environment_context>")
                and value.strip().endswith("</environment_context>")
            ):
                continue

        message = {"role": role, "content": _content(value, trajectory_path, text_only=text_only)}
        calls = {}
        for call in step.get("tool_calls") or []:
            call_id = call["tool_call_id"]
            if call_id in calls:
                raise ValueError(f"第 {step['step_id']} 步的工具调用 ID 重复 {call_id!r}")
            calls[call_id] = {
                "id": call_id,
                "type": "function",
                "function": {"name": call["function_name"], "arguments": call["arguments"]},
            }
        if calls:
            message["tool_calls"] = list(calls.values())
        if value or calls:
            messages.append(message)
            has_target |= role == "assistant" and has_user
            has_user |= role == "user"

        observation = step.get("observation") or {}
        for result in observation.get("results", []):
            call_id = result.get("source_call_id")
            value = result.get("content")
            if value is None:
                continue
            content = _content(value, trajectory_path, text_only=text_only)
            if call_id is not None:
                if call_id not in calls:
                    raise ValueError(f"第 {step['step_id']} 步的工具结果找不到调用 {call_id!r}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "name": calls[call_id]["function"]["name"],
                    "content": content,
                })
            else:
                messages.append({"role": "system" if role == "system" else "user", "content": content})

    if not has_target:
        return None

    sample = {
        "messages": messages,
        "metadata": {
            "trajectory_path": str(trajectory_path.resolve()),
            "schema_version": version,
            "session_id": trajectory.get("session_id"),
            "model_name": agent.get("model_name"),
        },
    }
    if agent.get("tool_definitions"):
        sample["tools"] = agent["tool_definitions"]
    return sample


def _verifier_reward(trajectory_path):
    verifier = trajectory_path.parent.parent / "verifier"
    reward_json = verifier / "reward.json"
    reward_text = verifier / "reward.txt"
    if reward_json.is_file():
        value = json.loads(reward_json.read_text(encoding="utf-8")).get("reward")
    elif reward_text.is_file():
        value = reward_text.read_text(encoding="utf-8").strip()
    else:
        return None
    if value is None:
        return None
    reward = float(value)
    if not math.isfinite(reward):
        raise ValueError("验证器奖励必须是有限数值")
    return reward


def _check_replay_alignment(trajectory_path, trajectory, atif_data):
    trial = trajectory_path.parent.parent
    report_path = trial / "alignment.json"
    if not report_path.is_file():
        raise MissingReplayAlignment(str(report_path))
    report = json.loads(report_path.read_bytes())
    if (report.get("schema_version") != 1
            or report.get("session_id") != trajectory["session_id"]
            or report.get("verifier_reward") != 1):
        raise ValueError(f"回放报告与成功试验不匹配 {report_path}")

    simulation_path = trial / "artifacts/simulation-result.json"
    if (report["atif_sha256"] != hashlib.sha256(atif_data).hexdigest()
            or report["simulation_result_sha256"] != hashlib.sha256(simulation_path.read_bytes()).hexdigest()):
        raise ValueError(f"ATIF 或仿真产物与回放报告的 SHA-256 不匹配 {report_path}")

    replay = report["replay"]
    actions = replay["actions"]
    if type(actions) is not int or actions <= 0 or replay["observations"] != actions + 1:
        raise ValueError(f"回放报告中的动作与观测数量不匹配 {report_path}")
    agent_dir = trajectory_path.parent
    for image in report["atif_images"]:
        image_path = (agent_dir / image["path"]).resolve()
        if (not image_path.is_relative_to(agent_dir)
                or hashlib.sha256(image_path.read_bytes()).hexdigest() != image["sha256"]):
            raise ValueError(f"图片与回放报告的 SHA-256 不匹配 {image_path}")
    return report_path


def load_sft_sample(trajectory_path, *, text_only=False, drop_codex_context=False, require_alignment=False):
    """读取 ATIF，可要求同一试验提供匹配的逐步回放报告。"""
    trajectory_path = trajectory_path.resolve()
    atif_data = trajectory_path.read_bytes()
    trajectory = json.loads(atif_data)
    if require_alignment:
        report_path = _check_replay_alignment(trajectory_path, trajectory, atif_data)
    sample = trajectory_to_sft(
        trajectory, trajectory_path, text_only=text_only, drop_codex_context=drop_codex_context,
    )
    if sample is not None and require_alignment:
        sample["metadata"]["alignment_path"] = str(report_path)
    return sample


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="ATIF 文件或递归查找 trajectory.json 的目录")
    parser.add_argument("-o", "--output", required=True, type=Path, help="输出 JSONL 文件")
    screening = parser.add_mutually_exclusive_group()
    screening.add_argument("--all-trajectories", action="store_true", help="同时接受失败和未判分的轨迹")
    screening.add_argument("--require-alignment", action="store_true", help="只导出回放报告与原始轨迹匹配的成功试验")
    parser.add_argument("--text-only", action="store_true", help="仅导出无媒体的轨迹，消息正文使用字符串")
    parser.add_argument("--drop-codex-context", action="store_true", help="移除 Codex 轨迹首条任务前的运行环境提示")
    args = parser.parse_args()

    paths = set()
    for path in args.inputs:
        if path.is_file():
            paths.add(path.resolve())
        elif path.is_dir():
            paths.update(item.resolve() for item in path.rglob("trajectory.json") if item.is_file())
        else:
            parser.error(f"输入路径不存在 {path}")
    if not paths:
        parser.error("未找到 ATIF 文件")
    if args.output.resolve() in paths:
        parser.error("输出文件与输入轨迹重合")

    output = args.output
    written = skipped_reward = skipped_alignment = skipped_media = skipped_targets = 0
    pending = None
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as handle:
            pending = Path(handle.name)
            for path in sorted(paths):
                try:
                    reward = _verifier_reward(path)
                    if not args.all_trajectories and reward != 1.0:
                        skipped_reward += 1
                        continue
                    sample = load_sft_sample(
                        path, text_only=args.text_only, require_alignment=args.require_alignment,
                        drop_codex_context=args.drop_codex_context,
                    )
                    if sample is None:
                        skipped_targets += 1
                        continue
                    sample["metadata"]["reward"] = reward
                    handle.write(json.dumps(sample, ensure_ascii=False, allow_nan=False) + "\n")
                    written += 1
                except MissingReplayAlignment:
                    skipped_alignment += 1
                except MediaInTextDataset:
                    skipped_media += 1
                except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
                    raise ValueError(f"{path}: {exc}") from exc

        counts = (
            f"导出 {written}/{len(paths)} 条，跳过未通过验证 {skipped_reward} 条，"
            f"缺少回放报告 {skipped_alignment} 条，含媒体 {skipped_media} 条，"
            f"缺少训练目标 {skipped_targets} 条"
        )
        if not written:
            raise ValueError(counts)
        pending.replace(output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)

    print(f"{counts}。输出 {output}", file=sys.stderr)


if __name__ == "__main__":
    main()
