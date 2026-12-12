"""根据仿真内部状态验证任务结果。"""


def verify_lift(env) -> bool:
    """按 Lift 的高度条件和最终夹持接触独立判定抓取任务。"""
    return bool(env._check_success() and env._check_grasp(env.robots[0].gripper, env.cube))
