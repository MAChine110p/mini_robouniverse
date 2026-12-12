"""创建基于 MuJoCo 的 Robosuite 仿真环境。"""

import robosuite as suite
from robosuite.controllers import load_composite_controller_config


def make_lift_env(*, render=False, horizon=1000, hard_reset=True, seed=None):
    """创建 Panda Lift 场景，使用 OSC_POSE 增量控制。"""
    return suite.make(
        env_name="Lift",
        robots="Panda",
        controller_configs=load_composite_controller_config(robot="Panda"),
        has_renderer=render,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        horizon=horizon,
        hard_reset=hard_reset,
        seed=seed,
    )
