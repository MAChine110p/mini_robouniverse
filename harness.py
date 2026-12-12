"""将 Panda Lift 的观测和机器人技能封装为有限的工具接口。"""

import sys
from contextlib import redirect_stdout
from functools import wraps
from inspect import signature
from math import dist, isfinite

from skills.grasp import close_gripper, open_gripper, pick
from skills.motion import move_to
from skills.observe import get_scene_state
from skills.place import place


def _position(x, y, z):
    coordinates = (x, y, z)
    try:
        if all(type(value) in (int, float) and isfinite(value) for value in coordinates):
            return coordinates
    except OverflowError:
        pass
    raise ValueError("x、y、z 必须是有限数值")


class Harness:
    """封装已重置的 Panda Lift 环境。创建、重置和关闭由调用方负责。"""

    def __init__(self, env, *, render=False):
        self._env = env
        self._render = render

    def tools(self):
        """返回模型可以调用的工具白名单。"""
        return {
            "observe": self.observe,
            "pick": self.pick,
            "move_to": self.move_to,
            "open_gripper": self.open_gripper,
            "close_gripper": self.close_gripper,
            "place": self.place,
        }

    def observe(self) -> dict:
        """读取 Panda 关节位置、末端位置和夹爪开口宽度。"""
        obs = self._env._get_observations(force_update=True)
        gripper_qpos = obs["robot0_gripper_qpos"]
        return {
            "joint_pos": obs["robot0_joint_pos"].tolist(),
            "eef_pos": obs["robot0_eef_pos"].tolist(),
            "gripper_width": float(abs(gripper_qpos[0] - gripper_qpos[1])),
        }

    def pick(self) -> dict:
        """自动定位、抓取并抬起方块，返回执行结果和最后阶段。"""
        cube_pos = get_scene_state(self._env)["cube_pos"]
        return pick(self._env, cube_pos, render=self._render)

    def move_to(self, x: float, y: float, z: float) -> dict:
        """把末端移向指定世界坐标（米），保持夹爪目标。"""
        target = _position(x, y, z)
        return {"success": move_to(self._env, target, render=self._render)}

    def open_gripper(self) -> dict:
        """在当前位置张开夹爪。"""
        return {"success": open_gripper(self._env, render=self._render)}

    def close_gripper(self) -> dict:
        """在当前位置闭合夹爪，尝试夹住方块。"""
        return {"success": close_gripper(self._env, render=self._render)}

    def place(self, x: float, y: float, z: float) -> dict:
        """将已夹持的方块放到指定世界坐标（米）。"""
        target = _position(x, y, z)
        if not get_scene_state(self._env)["grasped"]:
            return {"success": False, "error": "夹爪当前未夹持方块"}

        place(self._env, target, render=self._render)
        state = get_scene_state(self._env)
        return {"success": not state["grasped"] and dist(state["cube_pos"], target) < 0.03}


def _mcp_tool(tool):
    from pydantic import StrictFloat

    # 在事件循环线程内完整执行一次技能，避免并行调用交错推进同一环境。
    @wraps(tool)
    async def call(*args, **kwargs):
        return tool(*args, **kwargs)

    # 在 MCP 参数转换时保留数值边界，避免布尔值和字符串被转换为坐标。
    tool_signature = signature(tool)
    call.__signature__ = tool_signature.replace(parameters=[
        param.replace(annotation=StrictFloat) if param.annotation is float else param
        for param in tool_signature.parameters.values()
    ])
    return call


def main():
    try:
        from mcp.server import MCPServer
    except ImportError:
        from mcp.server.fastmcp import FastMCP as MCPServer

    # stdio 的 stdout 用于传输 MCP 消息，仿真启动日志走 stderr。
    with redirect_stdout(sys.stderr):
        from simulation.environment import make_lift_env

        env = make_lift_env(seed=42, render=False)

    try:
        with redirect_stdout(sys.stderr):
            env.reset()
        mcp = MCPServer("mini-robouniverse")
        for tool in Harness(env).tools().values():
            mcp.add_tool(_mcp_tool(tool))
        mcp.run(transport="stdio")
    finally:
        with redirect_stdout(sys.stderr):
            env.close()


if __name__ == "__main__":
    main()
