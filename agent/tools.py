"""为 LLM 描述机器人技能，验证参数并分发工具调用。"""

import json
from inspect import signature

from harness import Harness


def _tool_schema(name, description, *, takes_position=False):
    properties = {}
    if takes_position:
        properties = {
            axis: {"type": "number", "description": f"世界坐标 {axis}，单位为米。"}
            for axis in ("x", "y", "z")
        }
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    }


TOOL_SCHEMAS = [
    _tool_schema("observe", "读取 Panda 关节位置、末端位置和夹爪开口宽度。"),
    _tool_schema("pick", "自动定位、抓取并抬起方块。"),
    _tool_schema("move_to", "把机械臂末端移动到目标坐标，保持夹爪目标。", takes_position=True),
    _tool_schema("open_gripper", "在当前位置张开夹爪。"),
    _tool_schema("close_gripper", "在当前位置闭合夹爪，检查两侧指垫是否都接触方块。"),
    _tool_schema("place", "把已夹持的方块放下，使方块中心到达目标坐标。", takes_position=True),
]


def build_tools(env, *, render=False):
    """通过 Harness 将已重置的 Panda Lift 环境绑定到工具白名单。"""
    return Harness(env, render=render).tools()


def execute_tool(tools, name, arguments=None):
    """执行工具调用，参数可以是字典或模型返回的 JSON 字符串。"""
    tool = tools.get(name)
    if tool is None:
        return {"success": False, "error": f"未知工具 {name}"}

    try:
        if isinstance(arguments, str):
            arguments = json.loads(arguments)
        elif arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            raise ValueError("工具参数必须是 JSON 对象")
        signature(tool).bind(**arguments)
    except (TypeError, ValueError) as exc:
        return {"success": False, "error": f"工具 {name} 的参数无效：{exc}"}

    try:
        return tool(**arguments)
    except ValueError as exc:
        return {"success": False, "error": f"工具 {name} 执行失败：{exc}"}
