"""随机重置 Panda Lift 场景，批量评估抓取和搬运。"""

import argparse
from collections import Counter

import numpy as np

from simulation.environment import make_lift_env
from skills.grasp import pick
from skills.observe import get_scene_state
from skills.place import place


PICK_FAILURE_REASONS = {
    "open": "夹爪开口未达到 7.5 厘米",
    "approach": "末端未到达方块上方",
    "descend": "末端未到达抓取位置",
    "grasp": "两侧指垫未同时接触方块",
    "lift": "未达到保持夹持且抬高至少 10 厘米的条件",
}
PLACE_TOLERANCE = 0.03


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=50, help="测试轮数，默认 50")
    parser.add_argument("--seed", type=int, default=42, help="随机种子，默认 42")
    args = parser.parse_args()
    if args.trials < 1 or args.seed < 0:
        parser.error("测试轮数须为正整数，种子须为非负整数")

    grasp_successes = 0
    place_successes = 0
    placement_errors = []
    failures = Counter()

    print(f"搬运测试，共 {args.trials} 轮，随机种子 {args.seed}")
    env = make_lift_env(render=False, horizon=1000, seed=args.seed)
    try:
        for trial in range(1, args.trials + 1):
            env.reset()
            cube_pos = get_scene_state(env)["cube_pos"]
            target = cube_pos + np.array([0.1, 0, 0])
            label = f"第 {trial:02d} 轮，方块初始位置 {np.round(cube_pos, 4)} 米"

            grasp = pick(env, cube_pos)
            if not grasp["success"]:
                stage = grasp["stage"]
                reason = PICK_FAILURE_REASONS.get(stage, "未满足抓取阶段的完成条件")
                failures[(stage, reason)] += 1
                print(f"{label}，抓取失败 [{stage}] {reason}")
                continue

            grasp_successes += 1
            place(env, target)
            final_pos = get_scene_state(env)["cube_pos"]
            error = float(np.linalg.norm(final_pos - target))
            if not np.isfinite(error):
                reason = "最终位置误差不是有限数值"
                failures[("place", reason)] += 1
                print(f"{label}，搬运失败 [place] {reason}")
                continue

            placement_errors.append(error)
            if error < PLACE_TOLERANCE:
                place_successes += 1
                print(f"{label}，搬运成功，误差 {error * 100:.3f} 厘米")
            else:
                reason = "最终位置误差达到或超过 3 厘米"
                failures[("place", reason)] += 1
                print(f"{label}，搬运失败 [place] {reason}，实测 {error * 100:.3f} 厘米")
    finally:
        env.close()

    print(f"\n抓取成功率 {grasp_successes / args.trials:.1%}（{grasp_successes}/{args.trials}）")
    print(f"搬运成功率 {place_successes / args.trials:.1%}（{place_successes}/{args.trials}）")
    if placement_errors:
        mean_error = np.mean(placement_errors) * 100
        print(f"平均放置位置误差 {mean_error:.3f} 厘米（{len(placement_errors)} 轮有效测量）")
    else:
        print("平均放置位置误差 N/A（无有效测量）")

    print("失败阶段及原因")
    for (stage, reason), count in failures.most_common():
        print(f"  [{stage}] {reason}，{count} 次")
    if not failures:
        print("  无")


if __name__ == "__main__":
    main()
