"""Public tools for a DROID episode, with an optional isolated stdio interface."""

import argparse
import base64
from contextlib import redirect_stdout
from io import BytesIO
import json
import sys

from agent.tools import _tool_schema, execute_tool
from harness import _position
from skills.motion import move_to as move_skill


TOOL_SCHEMAS = [
    _tool_schema("observe", "读取机器人关节、末端位姿、夹爪开口、已用仿真时间和超时状态。"),
    _tool_schema("move_to", "复用闭环运动技能，把夹爪末端移到世界坐标（米），保持朝向。", takes_position=True),
    {
        "type": "function",
        "function": {
            "name": "action",
            "description": "执行世界坐标增量 [dx,dy,dz,rx,ry,rz,grip]，每项在 [-1,1]。夹爪负值张开、零保持、正值闭合。",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "array", "items": {"type": "number"},
                                           "minItems": 7, "maxItems": 7}},
                "required": ["command"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "camera",
            "description": "读取相机画面。工具输出包含 JPEG 图像。",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "enum": [
                    "overview", "exterior_image_1_left", "exterior_image_2_left", "wrist_image_left",
                ]}},
                "additionalProperties": False,
            },
        },
    },
]


def build_droid_tools(env):
    """Expose JSON-friendly observations and actions through a fixed allowlist."""
    def observe():
        """读取 Panda 自身状态。"""
        return env.observe()

    def move_to(x: float, y: float, z: float):
        """使用闭环控制移动到世界坐标 (米)。"""
        target = _position(x, y, z)
        return {"reached": move_skill(env, target, state_reader=lambda robot: {
            "eef_pos": robot.fingertip_pos,
        })}

    def action(command: list[float]):
        """执行三维平移、三维旋转和夹爪开合指令，各项范围 [-1, 1]。"""
        return env.step(command)

    def camera(name: str = "overview"):
        """查看指定机位。"""
        from PIL import Image

        with BytesIO() as data:
            Image.fromarray(env.camera(name)).save(data, format="JPEG", quality=82)
            encoded = base64.b64encode(data.getvalue()).decode("ascii")
        return {"type": "image", "mime_type": "image/jpeg", "data": encoded}

    return {"observe": observe, "move_to": move_to, "action": action, "camera": camera}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=int, required=True)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()

    with redirect_stdout(sys.stderr):
        from evaluation.droid_tasks import instruction
        from simulation.droid_environment import DroidEnvironment

        task = instruction(args.episode)
        env = DroidEnvironment(args.episode)
        if args.seed is not None:
            env.reset(seed=args.seed)

    tools = build_droid_tools(env)
    try:
        # A separate agent process sees only JSON messages. Its requests never
        # receive a Python callable, a MuJoCo handle or a score.
        print(json.dumps({"instruction": task, "tools": TOOL_SCHEMAS}, ensure_ascii=False), flush=True)
        for line in sys.stdin:
            try:
                request = json.loads(line)
                if not isinstance(request, dict) or type(request.get("name")) is not str:
                    raise ValueError("请求必须包含字符串 name")
                with redirect_stdout(sys.stderr):
                    response = execute_tool(tools, request["name"], request.get("arguments"))
            except ValueError as error:
                response = {"success": False, "error": str(error)}
            print(json.dumps(response, ensure_ascii=False, allow_nan=False), flush=True)
    finally:
        env.close()


if __name__ == "__main__":
    main()
