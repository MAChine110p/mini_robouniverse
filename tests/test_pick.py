"""多次重置 Panda Lift 场景，统计抓取成功率。"""

from collections import Counter

from simulation.environment import make_lift_env
from skills.grasp import pick
from skills.observe import get_scene_state


def main():
    env = make_lift_env(horizon=500)
    num_trials = 50
    success_count = 0
    failures = Counter()

    try:
        for trial in range(1, num_trials + 1):
            env.reset()
            state = get_scene_state(env)
            result = pick(env, state["cube_pos"])

            if result["success"]:
                success_count += 1
            else:
                failures[result["stage"]] += 1

            print(f"Trial {trial}: {result}")
    finally:
        env.close()

    print("Success rate:", success_count / num_trials)
    print("Failures:", failures)


if __name__ == "__main__":
    main()
