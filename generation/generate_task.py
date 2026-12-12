"""将本地 DROID 演示逐条交给 Codex，并独立验收 MuJoCo 任务。"""

import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile

from droid import episodes, prepare_demo


ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "generation/prompts/real2sim.md"
VALIDATOR = ROOT / "generation/validate_task.py"
REQUIRED_FILES = ("task.json", "scene.py", "policy.py", "verifier.py", "REPORT.md")
TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens")


def positive(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("请输入正整数")
    return number


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/datasets/droid_100")
    parser.add_argument("--output", type=Path, default=ROOT / "tasks")
    parser.add_argument("--episode", type=int, action="append", help="指定 episode，可重复")
    parser.add_argument("--limit", type=positive, default=5, help="本次最多处理的待生成任务数")
    parser.add_argument("--attempts", type=positive, default=2, help="每条演示的最大尝试次数")
    parser.add_argument("--timeout", type=positive, default=1800, help="单次 Codex 的超时秒数")
    parser.add_argument("--verify-timeout", type=positive, default=120, help="单次评测的超时秒数")
    parser.add_argument("--retry-failed", action="store_true", help="本次也选取此前已耗尽重试的任务")
    parser.add_argument("--dry-run", action="store_true", help="仅列出选中的演示")
    parser.add_argument("--model", help="指定 Codex 模型，默认沿用 CLI 配置")
    parser.add_argument("--codex", default="codex", help="Codex CLI 可执行文件")
    parser.add_argument("--sim-python", type=Path, default=ROOT / ".venv/bin/python",
                        help="安装 MuJoCo 和 Robosuite 的 Python")
    args = parser.parse_args()
    args.dataset = args.dataset.resolve()
    args.output = args.output.resolve()
    args.sim_python = args.sim_python.absolute()
    return args


def save_json(path, payload):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def run_process(command, *, cwd, stdout, stderr, timeout, prompt=None):
    # 新进程组允许超时和 Ctrl+C 时同时停止 CLI 及其派生进程。
    with stdout.open("w", encoding="utf-8") as out, stderr.open("w", encoding="utf-8") as err:
        with subprocess.Popen(
            command, cwd=cwd, stdout=out, stderr=err,
            stdin=subprocess.PIPE if prompt is not None else subprocess.DEVNULL,
            text=True, start_new_session=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        ) as process:
            try:
                process.communicate(prompt, timeout=timeout)
                return {"returncode": process.returncode, "timed_out": False}
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
                for signum in (signal.SIGTERM, signal.SIGKILL):
                    try:
                        os.killpg(process.pid, signum)
                    except ProcessLookupError:
                        break
                    if signum == signal.SIGTERM:
                        try:
                            process.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            pass
                process.wait()
                if isinstance(error, KeyboardInterrupt):
                    raise
                return {"returncode": process.returncode, "timed_out": True}


def token_usage(events):
    totals = dict.fromkeys(TOKEN_FIELDS, 0)
    reported = False
    with events.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                reported = True
                for key in TOKEN_FIELDS:
                    count = event["usage"].get(key)
                    if type(count) is int and count >= 0:
                        totals[key] += count
    return totals if reported else None


def log_tail(path):
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 4096))
        return stream.read().decode("utf-8", errors="replace").strip()


def verify_candidate(args, source, candidate, logs):
    missing = [name for name in REQUIRED_FILES if not (source / name).is_file()]
    if missing:
        raise ValueError(f"缺少交付文件：{', '.join(missing)}")
    if not (source / "REPORT.md").stat().st_size:
        raise ValueError("REPORT.md 为空")
    if source.is_symlink() or any(
        item.is_symlink() or not (item.is_file() or item.is_dir())
        for item in source.rglob("*")
    ):
        raise ValueError("任务目录含符号链接或特殊文件")
    shutil.copytree(source, candidate, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    stdout = logs / "verify.stdout.log"
    stderr = logs / "verify.stderr.log"
    process = run_process(
        [str(args.sim_python), "-I", "-B", str(VALIDATOR), str(candidate)],
        cwd=ROOT, stdout=stdout, stderr=stderr, timeout=args.verify_timeout,
    )
    if process["timed_out"]:
        raise ValueError(f"独立验证超过 {args.verify_timeout} 秒")
    if process["returncode"]:
        raise ValueError(f"独立验证失败\n{log_tail(stderr) or log_tail(stdout)}")
    lines = log_tail(stdout).splitlines()
    result = json.loads(lines[-1]) if lines else {}
    if not all(result.get(key) is True for key in
               ("reset_rejected", "passive_rejected", "reference_passed")):
        raise ValueError("独立验证未输出完整的通过记录")
    return result


def workspace_setup(workspace):
    for name in ("simulation", "model", "skills", "evaluation"):
        shutil.copytree(ROOT / name, workspace / name,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(ROOT / "harness.py", workspace)
    (workspace / "generation").mkdir()
    shutil.copy2(VALIDATOR, workspace / "generation")


def generate(args, codex, episode, task_id):
    final = args.output / task_id
    state = args.output / ".generation" / task_id
    state.mkdir(parents=True, exist_ok=True)
    status = state / "status.json"
    identity = {"dataset": str(args.dataset), "episode_index": episode["episode_index"]}
    save_json(status, {**identity, "status": "running"})
    usage = []
    error = ""
    try:
        # 独立工作区让 Codex 的可写工作目录不包含原始仓库。
        with tempfile.TemporaryDirectory(prefix="real2sim-", dir="/tmp") as directory:
            workspace = Path(directory)
            workspace_setup(workspace)
            images = prepare_demo(args.dataset, episode, workspace / "demo")
            relative_task = Path("tasks") / task_id
            source = workspace / relative_task
            source.mkdir(parents=True)
            template = PROMPT.read_text(encoding="utf-8")
            command = [codex, "-a", "never", "exec", "--sandbox", "workspace-write",
                       "--skip-git-repo-check", "--json", "--color", "never"]
            if args.model:
                command.extend(["--model", args.model])
            for image in images:
                command.extend(["--image", str(image)])
            command.extend(["--", "-"])
            verify_command = shlex.join([
                str(args.sim_python), "-I", "-B", "generation/validate_task.py", str(relative_task),
            ])

            for attempt in range(1, args.attempts + 1):
                logs = Path(tempfile.mkdtemp(prefix="attempt-", dir=state))
                print(f"{task_id} · 尝试 {attempt}/{args.attempts} · {logs}", flush=True)
                prompt = (
                    f"{template}\n\n演示编号：{episode['episode_index']}\n"
                    f"交付目录：{relative_task}\n"
                    f"运行评测：{verify_command}\n"
                )
                if error:
                    prompt += f"\n上次尝试的独立验收反馈，请检查工作区后修复：\n{error}\n"
                events = logs / "codex.jsonl"
                execution = run_process(
                    command, cwd=workspace, stdout=events, stderr=logs / "codex.stderr.log",
                    timeout=args.timeout, prompt=prompt,
                )
                tokens = token_usage(events)
                usage.append(tokens)
                record = {**identity, "attempt": attempt, "codex": execution, "tokens": tokens}
                try:
                    with tempfile.TemporaryDirectory(prefix=".candidate-", dir=args.output) as bundle:
                        candidate = Path(bundle) / task_id
                        validation = verify_candidate(args, source, candidate, logs)
                        accepted = {
                            **record, "status": "accepted", "validation": validation,
                            "verified_at": datetime.now(timezone.utc).isoformat(),
                        }
                        save_json(candidate / "validation.json", accepted)
                        save_json(logs / "result.json", accepted)
                        if final.exists() or final.is_symlink():
                            raise FileExistsError(f"任务产物已存在：{final}")
                        candidate.rename(final)
                    save_json(status, accepted)
                    print(f"{task_id} · 独立验证通过 · {final}", flush=True)
                    return True, usage
                except (OSError, ValueError) as failure:
                    error = str(failure)
                    if execution["timed_out"]:
                        error = f"Codex 超时（{args.timeout} 秒）\n{error}"
                    elif execution["returncode"]:
                        error = f"Codex 退出码 {execution['returncode']}\n{error}"
                    save_json(logs / "result.json", {**record, "status": "failed", "error": error})
                    print(f"{task_id} · {error}", flush=True)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as failure:
        error = str(failure)
        if isinstance(failure, subprocess.CalledProcessError) and failure.stderr:
            error += f"\n{failure.stderr.strip()}"
        print(f"{task_id} · {error}", flush=True)

    save_json(status, {**identity, "status": "failed", "error": error})
    return False, usage


def select(args, available):
    requested = sorted(set(args.episode)) if args.episode else sorted(available)
    unknown = set(requested) - available.keys()
    if unknown:
        raise ValueError(f"不存在的 episode：{', '.join(map(str, sorted(unknown)))}")
    selected = []
    for index in requested:
        episode = available[index]
        task_id = f"droid_{index:06d}"
        state = args.output / ".generation" / task_id
        final = args.output / task_id
        if final.exists() or final.is_symlink():
            try:
                report = read_json(final / "validation.json") if final.is_dir() else {}
            except (OSError, ValueError):
                report = {}
            if (report.get("status"), report.get("dataset"), report.get("episode_index")) != (
                "accepted", str(args.dataset), index,
            ):
                print(f"{task_id} · 已有同名产物，跳过 · {final}", file=sys.stderr)
            continue
        report = read_json(state / "status.json")
        if (report.get("status") == "failed" and report.get("dataset") == str(args.dataset)
                and not args.retry_failed):
            continue
        if episode["length"] >= 2 and any(task.strip() for task in episode["tasks"]):
            selected.append((task_id, episode))
            if len(selected) == args.limit:
                break
    return selected


def run(args, available):
    selected = select(args, available)
    if args.dry_run:
        for task_id, episode in selected:
            print(f"{task_id} · {episode['length']} 帧 · {' / '.join(episode['tasks'])}")
        print(f"共选中 {len(selected)} 条演示")
        return 0
    if not selected:
        print("没有符合条件的待处理任务。可用 --dry-run 查看选择，或用 --retry-failed 重试失败任务。")
        return 0
    codex = shutil.which(args.codex)
    if not codex or not shutil.which("ffmpeg") or not os.access(args.sim_python, os.X_OK):
        raise ValueError("需要可执行的 Codex CLI、FFmpeg 和 --sim-python")
    codex = os.path.abspath(codex)
    passed = 0
    usage = []
    for task_id, episode in selected:
        accepted, attempts = generate(args, codex, episode, task_id)
        passed += accepted
        usage.extend(attempts)
    totals = {key: sum(item[key] for item in usage if item is not None) for key in TOKEN_FIELDS}
    print(f"完成 {len(selected)} 条 · 通过 {passed} · 失败 {len(selected) - passed}")
    print(f"已报告的 token · {json.dumps(totals)} · {usage.count(None)} 次尝试未报告")
    return 0 if passed == len(selected) else 1


def main():
    args = arguments()
    try:
        available = episodes(args.dataset)
        if args.dry_run:
            return run(args, available)
        state = args.output / ".generation"
        state.mkdir(parents=True, exist_ok=True)
        with (state / "lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError(f"该输出目录已有调度器运行：{args.output}") from None
            return run(args, available)
    except ImportError as error:
        print(f"缺少数据读取依赖。请用安装了 pyarrow 的 Python 运行调度器。\n{error}", file=sys.stderr)
    except KeyboardInterrupt:
        print("\n已停止。重新运行会继续处理未完成的任务。", file=sys.stderr)
        return 130
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
