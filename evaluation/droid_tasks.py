"""Host-side DROID task registry and rollout entry point."""

from simulation.droid_scene import EPISODES, SCENES


INSTRUCTIONS = {
    0: "把桌上的马克笔放进锅里。",
    60: "把绿色方块放进碗里。",
    66: "把橙色玩具放进半开的木盒里。",
    74: "把黄色马克杯沿桌面朝机械臂方向移动约 20 厘米，保持杯身直立。",
    77: "把打开的抽屉推到完全关上。",
    91: "把黄色方块放进蓝杯里。",
}


def instruction(episode):
    from .droid_catalog import TASKS

    if type(episode) is not int or episode not in EPISODES:
        raise ValueError(f"Unknown DROID episode: {episode}")
    if episode in INSTRUCTIONS:
        return INSTRUCTIONS[episode]
    return TASKS[episode].instruction


def verify(env):
    """Evaluate trajectory integrity and the terminal state without reading agent outputs."""
    integrity = env.integrity_failure
    if integrity:
        return False, integrity
    return verify_terminal(env)


def verify_terminal(env):
    """Evaluate goal state alone for reset and passive controls."""
    if env.episode in SCENES:
        from .droid_special_verifier import verify as check
    else:
        from .droid_verifier import verify as check
    return check(env)


def run_oracle(env):
    """Execute the host-only reference policy through physical controls."""
    if env.episode in SCENES:
        from .droid_special import run_oracle as run
    else:
        from .droid_oracle import run_oracle as run
    return run(env)


def run_droid_episode(run_agent, *, episode, seed=None):
    """Pass the instruction and allowlisted tools to a trusted agent adapter."""
    from agent.droid_tools import build_droid_tools
    from simulation.droid_environment import DroidEnvironment

    task = instruction(episode)
    env = DroidEnvironment(episode)
    try:
        if seed is not None:
            env.reset(seed=seed)
        result = run_agent(task, build_droid_tools(env))
        return result, verify(env)
    finally:
        env.close()
