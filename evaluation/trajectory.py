"""按 Panda Lift 的控制步记录状态和实际执行的动作。"""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4


class TrajectoryRecorder:
    """转发仿真操作，记录初始观测和每条控制指令执行后的状态。"""

    def __init__(self, env, initial_obs):
        self.env = env
        self.start_time = env.sim.data.time
        self.phase = "reset"
        self.samples = []
        self.record(initial_obs, action=None)

    def __getattr__(self, name):
        return getattr(self.env, name)

    def step(self, action):
        command = action.tolist()
        result = self.env.step(action)
        self.record(result[0], command)
        return result

    def record(self, obs, action):
        self.samples.append({
            "step": len(self.samples),
            "sim_time_s": float(self.env.sim.data.time - self.start_time),
            "phase": self.phase,
            "action": action,
            "eef_pos_m": obs["robot0_eef_pos"].tolist(),
            "eef_quat_xyzw": obs["robot0_eef_quat_site"].tolist(),
            "joint_pos_rad": obs["robot0_joint_pos"].tolist(),
            "joint_vel_rad_s": obs["robot0_joint_vel"].tolist(),
            "gripper_qpos_m": obs["robot0_gripper_qpos"].tolist(),
            "cube_pos_m": obs["cube_pos"].tolist(),
            "cube_quat_xyzw": obs["cube_quat"].tolist(),
        })


def save_lift_trajectory(directory, *, recorder, task, seed, result):
    """将通过 Lift 验证的一轮轨迹完整写入独立文件。"""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    episode_id = uuid4().hex
    path = directory / f"panda_lift_{episode_id}.json"
    payload = {
        "episode_id": episode_id,
        "scene": "Robosuite Lift / Panda",
        "task": task,
        "seed": seed,
        "agent_result": result,
        "success": True,
        "control_frequency_hz": recorder.control_freq,
        "sample_convention": "Step 0 is reset. Each later row records the action from the preceding observation and the resulting observation.",
        "action_fields": ["dx", "dy", "dz", "rx", "ry", "rz", "gripper"],
        "action_convention": "Normalized OSC_POSE command. Gripper -1 opens, 0 holds, 1 closes.",
        "samples": recorder.samples,
    }

    # 先写完临时文件，再发布 JSON，避免中断时留下不完整的轨迹。
    stream = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=directory, prefix=".panda_lift_", delete=False
    )
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(payload, stream, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
