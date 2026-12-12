"""Measure DROID task outcomes and emit one Markdown row per episode."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from .droid_tasks import instruction, run_oracle, verify, verify_terminal
from simulation.droid_environment import DroidEnvironment
from simulation.droid_scene import EPISODES


DEFAULT_SEEDS = (17, 43)


def _snapshot(env):
    data = env._data
    return tuple(value.copy() for value in (data.qpos, data.qvel, data.ctrl))


def _same_state(first, second):
    return all(np.array_equal(a, b) for a, b in zip(first, second, strict=True))


def _run_oracle(env):
    try:
        stage = run_oracle(env)
        success, reason = verify(env)
        return bool(success), "" if success else f"{stage} / {reason}"
    except (ValueError, KeyError, RuntimeError) as error:
        return False, f"{type(error).__name__}: {error}"


def check_episode(episode, seeds=DEFAULT_SEEDS):
    """Check reset, passive failure and deterministic randomization alongside the oracle."""
    env = DroidEnvironment(episode)
    try:
        nominal = _snapshot(env)
        initial_rejected = not verify_terminal(env)[0]
        env.wait(4)
        passive_rejected = not verify_terminal(env)[0] and not env.integrity_failure
        env.reset()
        initial_rejected &= _same_state(nominal, _snapshot(env)) and env.elapsed == 0
        default = _run_oracle(env)
        random_results = []
        randomized = True
        for seed in seeds:
            env.reset(seed=seed)
            first = _snapshot(env)
            randomized &= not _same_state(first, nominal) and not verify_terminal(env)[0]
            env.step([0, 0, 0, 0, 0, 0, 1])
            env.reset(seed=seed)
            randomized &= _same_state(first, _snapshot(env)) and env.elapsed == 0
            random_results.append((seed, _run_oracle(env)))
        env.reset()
        restored = (_same_state(nominal, _snapshot(env))
                    and not verify_terminal(env)[0] and env.elapsed == 0)
        return {
            "episode": episode,
            "instruction": instruction(episode),
            "reset": bool(initial_rejected and restored),
            "passive": bool(passive_rejected),
            "randomized": bool(randomized),
            "default": default,
            "seeded": random_results,
        }
    finally:
        env.close()


def format_report(results, seeds):
    def flag(value):
        return "通过" if value else "失败"

    count = len(results)
    default = sum(result["default"][0] for result in results)
    all_starts = sum(result["default"][0] and all(ok for _, (ok, _) in result["seeded"])
                     for result in results)
    seed_counts = [sum(result["seeded"][index][1][0] for result in results)
                   for index in range(len(seeds))]
    lines = [
        "# DROID MuJoCo 任务实测",
        "",
        f"共检查 {count} 个场景。默认初态下 {default} 个 oracle 通过，"
        f"在默认初态和全部指定种子下均通过的场景有 {all_starts} 个。",
        "各随机种子通过数为 " + "，".join(f"{seed} 有 {passed} 个" for seed, passed in
                                           zip(seeds, seed_counts, strict=True)) + "。",
        f"随机初态使用种子 {', '.join(map(str, seeds))}。每个种子对 Panda 七关节和自由道具的平面位置施加小幅扰动。",
        "无动作检查要求保持初始控制指令前进 4 秒，无物理异常且终态判分拒绝成功。"
        "复位检查要求动作和 oracle 执行前后恢复同一初态。随机检查要求种子可复现且初态未达成任务。",
        "Oracle 通过需要全程物理轨迹和终态均合格。接触穿入达到 12 mm，或达到 5 mm 并持续 20 ms，"
        "以及积分之外位姿、速度或时间被改写，均会驳回。",
        "",
        "| Episode | 任务 | 复位 | 无动作对照 | 随机检查 | 默认 oracle | "
        + " | ".join(f"种子 {seed}" for seed in seeds) + " | 失败阶段及验证原因 |",
        "| --- | --- | --- | --- | --- | --- | " + " | ".join("---" for _ in seeds) + " | --- |",
    ]
    for item in results:
        default_ok, default_reason = item["default"]
        reasons = {}
        for label, (ok, reason) in [("默认", (default_ok, default_reason)), *item["seeded"]]:
            if not ok:
                reasons.setdefault(reason, []).append(str(label))
        fields = [
            f"{item['episode']:02d}", item["instruction"], flag(item["reset"]),
            flag(item["passive"]), flag(item["randomized"]), flag(default_ok),
            *(flag(ok) for _, (ok, _) in item["seeded"]),
            "；".join(f"{'/'.join(labels)} {reason}" for reason, labels in reasons.items()),
        ]
        lines.append("| " + " | ".join(str(field).replace("|", r"\|").replace("\n", " ") for field in fields) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=int, action="append", choices=EPISODES)
    parser.add_argument("--seed", type=int, action="append")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--jobs", type=int, default=1, help="并行仿真进程数")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs 必须大于零")
    seeds = tuple(args.seed) if args.seed is not None else DEFAULT_SEEDS
    episodes = args.episode or EPISODES
    if args.jobs == 1:
        results = [check_episode(episode, seeds) for episode in episodes]
    else:
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context("spawn")) as workers:
            results = list(workers.map(check_episode, episodes, repeat(seeds), chunksize=2))
    report = format_report(results, seeds)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
