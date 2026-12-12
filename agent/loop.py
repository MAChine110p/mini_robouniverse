"""在模型和工具之间传递消息，直到模型结束任务或用完轮数。"""

import argparse
import json
from pathlib import Path

if __name__ == "__main__" and not __package__:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.tools import execute_tool


def run_agent(task, ask_model, tools, max_turns=5):
    """运行一次任务。每轮询问模型，并在需要时执行一个工具。"""
    messages = [{"role": "user", "content": task}]

    for _ in range(max_turns):
        decision = ask_model(messages)
        if decision["type"] == "final":
            return decision["text"]

        tool_name = decision["name"]
        print(f"调用工具 {tool_name}")
        result = execute_tool(tools, tool_name, decision.get("arguments"))
        print(f"工具返回 {result}")

        # 下一轮模型需要同时看到自己的工具请求和实际执行结果。
        messages.append({"role": "assistant", "content": decision})
        messages.append({"role": "tool", "name": tool_name, "content": result})

    return "达到最大轮数，任务未确认完成。"


def fake_model(messages):
    """模拟模型根据上一条消息决定下一步。"""
    last = messages[-1]

    if last["role"] == "user":
        return {"type": "tool", "name": "observe"}

    if last["name"] == "observe":
        return {"type": "tool", "name": "pick"}

    if last["content"]["success"]:
        return {"type": "final", "text": "方块已抓起。"}

    return {"type": "final", "text": "抓取失败。"}


def run_llm_agent(task, ask_model, tools, max_turns=5):
    """将真实模型的工具请求和执行结果逐轮写入消息历史。"""
    messages = [
        {
            "role": "system",
            "content": (
                "你在操作 Panda Lift 仿真。先调用 observe 观察场景，再用 pick 抓取。"
                "根据 pick 的实际返回值，用中文简短说明结果。"
                "如果抓取失败，报告失败及对应阶段。"
            ),
        },
        {"role": "user", "content": task},
    ]

    for _ in range(max_turns):
        reply = ask_model(messages)
        if not reply.tool_calls:
            return reply.content or "模型未返回任务结论。"

        messages.append({
            "role": "assistant",
            "content": reply.content,
            "tool_calls": [call.model_dump() for call in reply.tool_calls],
        })
        for call in reply.tool_calls:
            name = call.function.name
            print(f"调用工具 {name}")
            result = execute_tool(tools, name, call.function.arguments)
            print(f"工具返回 {result}")
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

    return "达到最大轮数，任务未确认完成。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm", action="store_true", help="调用真实模型并运行 Panda Lift 仿真")
    parser.add_argument("--render", action="store_true", help="打开 Panda Lift 仿真窗口")
    parser.add_argument("--seed", type=int, default=0, help="场景随机种子")
    parser.add_argument("--trials", type=int, help="串行采集轮数，种子从 --seed 递增")
    parser.add_argument("--output-dir", type=Path, help="保存成功轨迹的目录")
    args = parser.parse_args()
    task = "把方块抓起来"

    if not args.llm and (args.trials is not None or args.output_dir is not None):
        parser.error("--trials 和 --output-dir 需要 --llm")
    if args.trials is not None and args.trials < 1:
        parser.error("--trials 必须为正整数")
    if args.llm and args.seed < 0:
        parser.error("--seed 必须为非负整数")

    if args.llm:
        from agent.llm import build_model
        from agent.tools import TOOL_SCHEMAS
        from evaluation.rollout import run_lift_episode

        names = ("observe", "pick", "place")
        schemas = [schema for schema in TOOL_SCHEMAS if schema["function"]["name"] in names]
        try:
            ask_model = build_model(schemas)
        except ValueError as exc:
            parser.error(str(exc))

        output_dir = args.output_dir
        if args.trials is not None and output_dir is None:
            output_dir = Path(__file__).resolve().parents[1] / "data" / "rollouts"
        if output_dir is not None:
            try:
                output_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                parser.error(f"无法创建轨迹目录：{exc}")

        trials = args.trials or 1
        saved = 0
        for seed in range(args.seed, args.seed + trials):
            result, success = run_lift_episode(
                lambda tools: run_llm_agent(task, ask_model, tools),
                tool_names=names,
                seed=seed,
                render=args.render,
                task=task,
                trajectory_dir=output_dir,
            )
            print(result)
            print(f"Verifier 判定（seed={seed}）：{'抓取成功' if success else '抓取失败'}")
            saved += int(success)
        if output_dir is not None:
            print(f"已保存 {saved}/{trials} 条轨迹至 {output_dir}")
        return

    tools = {
        "observe": lambda: {"joint_pos": [0.0] * 7, "eef_pos": [0.1, 0.0, 0.9], "gripper_width": 0.08},
        "pick": lambda: {"success": True, "stage": "lift"},
    }
    print(run_agent(task, fake_model, tools))


if __name__ == "__main__":
    main()
