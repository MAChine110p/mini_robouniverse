"""读取 Robosuite Lift 场景观测。"""

import numpy as np


def get_scene_state(env):
    """刷新并读取已经初始化的 Lift 环境的当前状态。

    返回字典中的 `eef_pos` 是机械臂末端位置，`cube_pos` 是方块中心位置。
    两者都是以米为单位的三维坐标。`gripper_width` 是夹爪开口宽度，单位为米。
    `grasped` 表示左右夹指是否都与方块接触。
    读取观测不会推进仿真时间。
    """
    obs = env._get_observations(force_update=True)
    return {
        "eef_pos": obs["robot0_eef_pos"].copy(),
        "cube_pos": obs["cube_pos"].copy(),
        "gripper_width": float(abs(np.diff(obs["robot0_gripper_qpos"])[0])),
        "grasped": env._check_grasp(env.robots[0].gripper, env.cube),
    }
