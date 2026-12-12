"""执行一次 Panda 方块抓放，并按控制步保存完整轨迹。"""

import argparse
import json
from pathlib import Path

import numpy as np

from evaluation.trajectory import TrajectoryRecorder
from simulation.environment import make_lift_env
from skills.grasp import pick
from skills.observe import get_scene_state
from skills.place import place
from tests.test_place_batch import PLACE_TOLERANCE


def run_trial(seed):
    env = make_lift_env(render=False, horizon=1000, seed=seed)
    try:
        obs = env.reset()
        recorder = TrajectoryRecorder(env, obs)
        cube_start = obs["cube_pos"].copy()
        target = cube_start + np.array([0.10, 0.0, 0.0])

        recorder.phase = "pick"
        grasp = pick(recorder, cube_start)
        if grasp["success"]:
            recorder.phase = "place"
            place(recorder, target)

            # 撤离后保持夹爪打开，再观察半秒以读取释放后的方块位置。
            recorder.phase = "settle"
            hold_open = np.zeros(env.action_dim)
            hold_open[-1] = -1
            for _ in range(round(0.5 * env.control_freq)):
                recorder.step(hold_open)

        final_state = get_scene_state(env)
        final_pos = final_state["cube_pos"]
        error = float(np.linalg.norm(final_pos - target))
        released = bool(final_state["gripper_width"] >= 0.075 and not final_state["grasped"])
        return {
            "scene": "Robosuite Lift / Panda",
            "seed": seed,
            "control_frequency_hz": env.control_freq,
            "sample_convention": "Step 0 is reset. Later states are sampled after the recorded action.",
            "action_fields": ["dx", "dy", "dz", "rx", "ry", "rz", "gripper"],
            "action_convention": "Normalized OSC_POSE command. Gripper -1 opens, 0 holds, 1 closes.",
            "cube_start_m": cube_start.tolist(),
            "target_m": target.tolist(),
            "cube_final_m": final_pos.tolist(),
            "placement_error_m": error,
            "placement_tolerance_m": PLACE_TOLERANCE,
            "pick": grasp,
            "gripper_released": released,
            "passed": bool(grasp["success"] and released and error < PLACE_TOLERANCE),
            "samples": recorder.samples,
        }
    finally:
        env.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42, help="随机种子，默认 42")
    parser.add_argument("--output", type=Path, required=True, help="尚不存在的 JSON 输出路径")
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("种子须为非负整数")
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("输出目录须已存在，输出文件须为新文件")

    result = run_trial(args.seed)
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(payload + "\n")

    status = "通过" if result["passed"] else "失败"
    print(f"测试{status}，放置误差 {result['placement_error_m'] * 100:.3f} 厘米")
    print(f"轨迹共 {len(result['samples'])} 帧，已保存至 {args.output}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
