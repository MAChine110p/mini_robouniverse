"""验证 Panda Lift 的工具边界和独立抓取判定。"""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from agent.loop import fake_model, main, run_agent
from agent.tools import execute_tool
from evaluation.rollout import run_lift_episode


class HarnessTest(unittest.TestCase):
    def test_agent_uses_only_public_tools_and_observations(self):
        def run(tools):
            self.assertEqual(set(tools), {"observe", "pick", "place"})
            obs = execute_tool(tools, "observe")
            self.assertEqual(set(obs), {"joint_pos", "eef_pos", "gripper_width"})
            self.assertEqual(len(obs["joint_pos"]), 7)
            self.assertFalse(execute_tool(tools, "reset")["success"])
            self.assertFalse(execute_tool(tools, "place", {"x": True, "y": 0, "z": 0.83})["success"])
            return run_agent("把方块抓起来", fake_model, tools)

        result, success = run_lift_episode(run, tool_names=("observe", "pick", "place"))
        self.assertEqual(result, "方块已抓起。")
        self.assertTrue(success)

    def test_agent_claim_cannot_set_verifier_result(self):
        result, success = run_lift_episode(
            lambda tools: "方块已抓起。",
            tool_names=("observe", "pick"),
        )
        self.assertEqual(result, "方块已抓起。")
        self.assertFalse(success)

    def test_batch_records_control_steps_only_for_verified_successes(self):
        episodes = iter(range(3))

        def ask_model(messages):
            if len(messages) == 2:
                episode_number = next(episodes)
                if episode_number != 1:
                    request = {
                        "id": "pick_1",
                        "type": "function",
                        "function": {"name": "pick", "arguments": "{}"},
                    }
                    return SimpleNamespace(content=None, tool_calls=[SimpleNamespace(
                        id=request["id"],
                        function=SimpleNamespace(**request["function"]),
                        model_dump=lambda: request,
                    )])
            return SimpleNamespace(content="方块已抓起。", tool_calls=[])

        with TemporaryDirectory() as directory:
            argv = ["agent.loop", "--llm", "--trials", "3", "--seed", "42",
                    "--output-dir", directory]
            with patch("sys.argv", argv), patch("agent.llm.build_model", return_value=ask_model):
                main()
            paths = list(Path(directory).glob("*.json"))
            traces = [json.loads(path.read_text(encoding="utf-8")) for path in paths]

        self.assertEqual({trace["seed"] for trace in traces}, {42, 44})
        self.assertEqual(len({trace["episode_id"] for trace in traces}), 2)
        for trace in traces:
            samples = trace["samples"]
            self.assertTrue(trace["success"])
            self.assertIsNone(samples[0]["action"])
            self.assertEqual(samples[0]["sim_time_s"], 0)
            self.assertGreater(len(samples), 2)
            for index, sample in enumerate(samples[1:], start=1):
                self.assertEqual(sample["step"], index)
                self.assertGreater(sample["sim_time_s"], samples[index - 1]["sim_time_s"])
                self.assertEqual(len(sample["action"]), 7)
                self.assertEqual(len(sample["joint_pos_rad"]), 7)
            self.assertGreater(samples[-1]["cube_pos_m"][2], samples[0]["cube_pos_m"][2])


if __name__ == "__main__":
    unittest.main()
