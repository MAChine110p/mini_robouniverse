"""并行运行 Harbor 试验，并筛选通过独立验证的轨迹。"""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from uuid import uuid4

from training.train_sft import MissingReplayAlignment, load_sft_sample


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _screen_trial(trial, record):
    result_path = trial / "result.json"
    if not result_path.is_file():
        return "unfinished"
    result = _read_json(result_path)
    record["task"] = result["task_name"]
    if not result.get("finished_at"):
        return "unfinished"
    if exception := result.get("exception_info"):
        record["reason"] = exception["exception_type"]
        return "trial_error"

    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    reward = rewards.get("reward")
    if reward is None or result.get("reward_valid") is False:
        return "unverified"
    if type(reward) not in (int, float) or not math.isfinite(reward):
        raise ValueError("验证器奖励必须是有限数值")
    record["reward"] = reward
    if reward != 1:
        log = trial / "verifier/test-stdout.txt"
        if log.is_file():
            record["verifier_log"] = str(log)
        return "failed"

    # Panda 验证器单独导出控制轨迹。DROID 将轨迹留在已判分的侧车产物中。
    for relative in (
        "verifier/success-trajectory.json",
        "artifacts/simulation-result.json",
    ):
        artifact = trial / relative
        if artifact.is_file():
            record["simulation_artifact"] = str(artifact)
            break
    return "verified"


def _read_atif_sample(trial, record, *, require_alignment):
    trajectory_path = trial / "agent/trajectory.json"
    if not trajectory_path.is_file():
        return "missing_atif", None
    try:
        sample = load_sft_sample(
            trajectory_path, drop_codex_context=True, require_alignment=require_alignment,
        )
    except MissingReplayAlignment:
        return "missing_alignment", None
    if sample is None:
        return "missing_training_target", None
    sample["metadata"]["reward"] = record["reward"]
    line = json.dumps(sample, ensure_ascii=False, allow_nan=False) + "\n"
    record["atif"] = str(trajectory_path)
    if require_alignment:
        record["alignment"] = sample["metadata"]["alignment_path"]
    return "exported", line


def collect(job, output, *, require_alignment=False):
    """从单个 Harbor job 原子写入 SFT 文件与筛选报告。"""
    job = job.resolve()
    job_result = _read_json(job / "result.json")
    planned = job_result["n_total_trials"]
    trials = [
        path for path in sorted(job.iterdir())
        if path.is_dir() and ((path / "config.json").is_file() or (path / "result.json").is_file())
    ]
    output.mkdir(parents=True, exist_ok=True)
    records = []
    pending = []
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output, delete=False) as handle:
            pending.append(Path(handle.name))
            for trial in trials:
                record = {"trial": trial.name}
                records.append(record)
                line = None
                try:
                    record["status"] = _screen_trial(trial, record)
                    if record["status"] == "verified":
                        record["atif_status"], line = _read_atif_sample(trial, record, require_alignment=require_alignment)
                except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError) as exc:
                    field = "atif_status" if record.get("status") == "verified" else "status"
                    record[field] = "invalid_artifact"
                    record["reason"] = str(exc)
                if line is not None:
                    handle.write(line)

        trial_counts = dict(Counter(record["status"] for record in records))
        atif_counts = dict(Counter(record["atif_status"] for record in records if "atif_status" in record))
        report = {
            "job": str(job),
            "job_finished": bool(job_result.get("finished_at")),
            "planned_trials": planned,
            "trial_counts": trial_counts,
            "atif_counts": atif_counts,
            "trials": records,
        }
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output, delete=False) as handle:
            pending.append(Path(handle.name))
            json.dump(report, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        pending[0].replace(output / "success.sft.jsonl")
        pending[1].replace(output / "summary.json")
    finally:
        for path in pending:
            path.unlink(missing_ok=True)

    print(f"通过验证 {trial_counts.get('verified', 0)}/{planned}，"
          f"导出 SFT {atif_counts.get('exported', 0)} 条。报告 {output / 'summary.json'}")


def _positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("必须为正整数")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="运行并筛选一个新批次")
    run.add_argument("dataset", type=Path, help="Harbor 任务或本地数据集目录")
    run.add_argument("-i", "--include-task-name", action="append", default=[])
    run.add_argument("-n", "--concurrency", type=_positive, default=2)
    run.add_argument("-k", "--samples", type=_positive, default=1)
    run.add_argument("-a", "--agent", default="codex")
    run.add_argument("-m", "--model")
    run.add_argument("-o", "--jobs-dir", type=Path, default=Path("jobs/harbor-batch"))
    run.add_argument("--agent-env", action="append", default=[], metavar="KEY=VALUE")
    existing = commands.add_parser("collect", help="从已有批次重新筛选")
    existing.add_argument("job", type=Path)
    existing.add_argument("-o", "--output-dir", type=Path)
    existing.add_argument("--require-alignment", action="store_true", help="只导出回放报告与原始轨迹匹配的成功试验")
    args = parser.parse_args()

    try:
        if args.command == "collect":
            collect(args.job, args.output_dir or args.job / "collection", require_alignment=args.require_alignment)
            return 0

        job_name = f"batch-{uuid4().hex[:12]}"
        command = [
            "harbor", "run", "-p", str(args.dataset.resolve()), "-a", args.agent,
            "-n", str(args.concurrency), "-k", str(args.samples),
            "--jobs-dir", str(args.jobs_dir.resolve()), "--job-name", job_name,
        ]
        model = args.model or ("openai/gpt-6.2-sol" if args.agent == "codex" else None)
        if model:
            command.extend(["-m", model])
        for task in args.include_task_name:
            command.extend(["--include-task-name", task])
        for setting in args.agent_env:
            command.extend(["--agent-env", setting])

        job = args.jobs_dir / job_name
        print(f"Harbor 批次 {job}", flush=True)
        completed = subprocess.run(command, check=False)
        if (job / "result.json").is_file():
            collect(job, job / "collection")
        return completed.returncode
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
