"""Panda 末端运动与逐步收敛控制。"""

import numpy as np

from .observe import get_scene_state


def _run_until(env, target, gripper, reached, max_steps, render, state_reader=get_scene_state):
    """反复读取当前位置并修正末端运动，直到达到调用者指定的条件。

    `target` 是末端目标位置。`gripper` 指定夹爪动作，-1 张开，1 闭合，0 保持。
    `reached(state)` 用当前观测判断是否完成，在第一步之前和每次仿真步之后检查。
    最多执行 `max_steps` 步，`render=True` 时在每步后绘制画面。
    达成条件返回 True，步数用尽或环境结束且条件未达成时返回 False。
    """
    state = state_reader(env)
    for _ in range(max_steps):
        if reached(state):
            return True
        if env.done:
            return False

        # OSC_POSE 接收三维位置增量、三维旋转增量和一维夹爪指令。
        # 旋转增量留为零，位置误差越大，位置指令越大，最大幅度为 1。
        action = np.zeros(7)
        action[:3] = np.clip(10 * (target - state["eef_pos"]), -1, 1)
        action[6] = gripper
        env.step(action)
        if render:
            env.render()
        state = state_reader(env)

    return bool(reached(state))



def move_to(env, target, *, tolerance=0.008, max_steps=100, render=False, state_reader=get_scene_state):
    """将机械臂末端移向 `target`，并保持上一次的夹爪目标。

    `env` 是已经初始化的 Lift 环境，`target` 是以米为单位的 [x, y, z] 坐标。
    末端到目标的直线距离小于 `tolerance`（默认 8 毫米）时返回 True。
    达到 `max_steps` 或环境结束时仍未到达则返回 False。
    `render=True` 时显示运动过程。目标坐标格式无效时抛出 ValueError。
    """
    target = np.asarray(target, dtype=float)
    if target.shape != (3,) or not np.isfinite(target).all():
        raise ValueError("target 必须是由三个有限数值组成的坐标")
    # 夹爪指令为 0 时，Panda 保持上一次的夹爪目标。
    return _run_until(
        env, target, 0,
        lambda state: np.linalg.norm(target - state["eef_pos"]) < tolerance,
        max_steps, render, state_reader,
    )
