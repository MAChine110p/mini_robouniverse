import numpy as np

from .motion import move_to
from .grasp import open_gripper


def place(env, target, *, render=False):
    """将已经抓取的物体放置到指定目标位置。"""

    # 获取当前场景状态
    obs = env._get_observations(force_update=True)

    # 计算机械臂末端与物体的位置偏移
    offset = obs["robot0_eef_pos"] - obs["cube_pos"]
    release_pos = np.asarray(target, dtype=float) + offset

    # 计算目标上方的安全位置
    above_target = release_pos.copy()
    above_target[2] += 0.1

    # 保持夹爪闭合，移动到目标上方
    move_to(env, above_target, render=render)

    # 下降到放置位置
    move_to(env, release_pos, render=render)

    # 释放物体
    open_gripper(env, render=render)

    # 保持夹爪打开，向上撤离
    move_to(env, above_target, render=render)
