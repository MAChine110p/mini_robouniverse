"""管理 Agent 在仿真中的单轮任务。"""

from agent.tools import build_tools
from evaluation.metrics import verify_lift
from evaluation.trajectory import TrajectoryRecorder, save_lift_trajectory


def run_lift_episode(
    run_agent, *, tool_names, seed=0, render=False, trajectory_dir=None, task=None
):
    """向 Agent 提供白名单工具，可选地保存通过仿真验证的轨迹。"""
    from simulation.environment import make_lift_env

    env = make_lift_env(seed=seed, render=render)
    try:
        initial_obs = env.reset()
        tool_env = env
        if trajectory_dir is not None:
            tool_env = TrajectoryRecorder(env, initial_obs)
            tool_env.phase = "agent"
        available_tools = build_tools(tool_env, render=render)
        result = run_agent({name: available_tools[name] for name in tool_names})
        success = verify_lift(env)
        if success and trajectory_dir is not None:
            save_lift_trajectory(
                trajectory_dir, recorder=tool_env, task=task, seed=seed, result=result
            )
        return result, success
    finally:
        env.close()
