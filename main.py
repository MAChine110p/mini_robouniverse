"""用 Robosuite Lift 验证 Panda 从不同初始位置抓取方块。"""

import argparse

from simulation.environment import make_lift_env
from skills.grasp import pick


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=1, help="随机重置并抓取的次数")
    parser.add_argument("--seed", type=int, default=0, help="场景随机种子")
    parser.add_argument("--headless", action="store_true", help="关闭仿真窗口")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials 至少为 1")

    env = make_lift_env(
        render=not args.headless,
        hard_reset=False,
        seed=args.seed,
    )
    successes = 0
    try:
        for trial in range(1, args.trials + 1):
            obs = env.reset()
            object_pos = obs["cube_pos"].copy()
            result = pick(env, object_pos, render=not args.headless)
            successes += result["success"]
            print(
                f"{trial}/{args.trials} 方块起点 {object_pos.round(3).tolist()} "
                f"阶段 {result['stage']} 成功 {result['success']}"
            )
    finally:
        env.close()

    print(f"抓取成功 {successes}/{args.trials}")
    return int(successes != args.trials)


if __name__ == "__main__":
    raise SystemExit(main())
