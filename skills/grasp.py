"""Panda 夹爪控制与闭环抓取。"""

import numpy as np

from .motion import _run_until, move_to
from .observe import get_scene_state


def open_gripper(env, *, max_steps=50, render=False):
    """以当前末端位置为目标，张开已经初始化的 Lift 环境中的 Panda 夹爪。

    观测到开口达到 7.5 厘米时返回 True。达到 `max_steps` 或环境结束时
    开口仍未达到阈值则返回 False。`render=True` 时显示张爪过程。
    """
    target = get_scene_state(env)["eef_pos"]
    return _run_until(
        env, target, -1,
        lambda state: state["gripper_width"] >= 0.075,
        max_steps, render,
    )



def close_gripper(env, *, max_steps=50, render=False):
    """以当前末端位置为目标，闭合已经初始化的 Lift 环境中的 Panda 夹爪。

    两侧指垫都接触方块时返回 True。达到 `max_steps` 或环境结束时
    仍未同时接触则返回 False。`render=True` 时显示闭爪过程。
    """
    target = get_scene_state(env)["eef_pos"]
    return _run_until(
        env, target, 1, lambda state: state["grasped"], max_steps, render,
    )



def pick(env, object_pos, *, render=False):
    """在已经初始化的 Lift 环境中抓取并抬起方块。

    `object_pos` 是方块中心的初始 [x, y, z] 坐标，单位为米。机械臂先用它
    定位方块上方，再根据最新观测下降、夹紧并抬升。`render=True` 时显示抓取过程。
    返回字典的 `success` 表示方块是否在保持夹持时被抬高至少 10 厘米。
    `stage` 记录最后执行的阶段，依次为 `open`（张爪）、`approach`（移到方块上方）、
    `descend`（下降）、`grasp`（夹紧）、`lift`（抬升）。坐标格式无效时抛出 ValueError。
    """
    object_pos = np.asarray(object_pos, dtype=float)
    if object_pos.shape != (3,) or not np.isfinite(object_pos).all():
        raise ValueError("object_pos 必须是由三个有限数值组成的坐标")

    # 张爪后先移到方块上方，再垂直下降，避免沿桌面横向碰撞方块。
    if not open_gripper(env, render=render):
        return {"success": False, "stage": "open"}
    if not move_to(env, object_pos + [0, 0, 0.10], render=render):
        return {"success": False, "stage": "approach"}
    # 方块在 reset() 后会落到桌面。下降前重新读取位置，
    # 用落稳后的高度定位抓取点，也用它作为抬升高度的基准。
    cube_pos = get_scene_state(env)["cube_pos"]
    initial_height = cube_pos[2]
    if not move_to(env, cube_pos + [0, 0, 0.01], tolerance=0.003, render=render):
        return {"success": False, "stage": "descend"}

    # 两侧指垫同时接触方块才离开夹紧阶段。
    if not close_gripper(env, render=render):
        return {"success": False, "stage": "grasp"}

    # 抬升时继续施加闭爪指令，并检查方块本身是否被抬起。
    target = get_scene_state(env)["eef_pos"] + [0, 0, 0.15]
    lifted = _run_until(
        env, target, 1,
        lambda state: state["grasped"] and state["cube_pos"][2] - initial_height >= 0.10,
        100, render,
    )
    return {"success": lifted, "stage": "lift"}
