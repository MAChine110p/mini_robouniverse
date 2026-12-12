"""Integration tests for the DROID task environment and its agent boundary."""

import json
import subprocess
import sys
import unittest
from contextlib import closing

import mujoco
import numpy as np

from agent.droid_tools import TOOL_SCHEMAS, build_droid_tools
from agent.tools import execute_tool
from evaluation.droid_tasks import instruction, run_droid_episode, run_oracle, verify, verify_terminal
from simulation.droid_environment import DroidEnvironment
from simulation.droid_scene import EPISODES
from simulation.trajectory import TrajectoryRecorder


# Each entry has a physically successful nominal rollout in the benchmark.
VERIFIED_EPISODES = (0, 8, 27, 33, 60, 66, 68, 74, 77, 89, 91)


class DroidTasksTest(unittest.TestCase):
    def test_move_pose_records_each_control_target_for_replay(self):
        with closing(DroidEnvironment(21)) as env, closing(DroidEnvironment(21)) as replay:
            recorder = TrajectoryRecorder(env.observe())
            env.control_observer = recorder.record_step
            env.move_pose([0.45, 0.0, 0.3])
            env.wait(0)

            self.assertGreater(len(recorder.actions), 1)
            self.assertEqual(recorder.observations[0], replay.observe())
            self.assertEqual(recorder.observations[-1], env.observe())
            for action, observation in zip(recorder.actions, recorder.observations[1:], strict=True):
                self.assertGreater(action["physics_steps"], 0)
                replay._data.ctrl[:] = action["ctrl"]
                replay._advance(action["physics_steps"])
                self.assertEqual(replay.observe(), observation)

    def test_authored_oracles_complete_tasks(self):
        for episode in VERIFIED_EPISODES:
            for seed in (None, 17, 43):
                with self.subTest(episode=episode, seed=seed), closing(DroidEnvironment(episode)) as env:
                    if seed is not None:
                        env.reset(seed=seed)
                    self.assertFalse(verify(env)[0])
                    stage = run_oracle(env)
                    success, reason = verify(env)
                    self.assertTrue(success, f"{stage}: {reason}")
                    self.assertGreater(env.elapsed, 0)
                    env.reset(seed=seed)
                    self.assertFalse(verify(env)[0])

    def test_every_scene_rejects_no_action_and_resets_after_motion(self):
        for episode in EPISODES:
            with self.subTest(episode=episode), closing(DroidEnvironment(episode)) as env:
                self.assertTrue(instruction(episode).strip())
                original = env._data.qpos.copy()
                initial_control = env._data.ctrl.copy()
                self.assertFalse(verify(env)[0])
                env.wait(4)
                self.assertFalse(verify(env)[0])
                env.step([0.3, 0, 0, 0, 0, 0, 1])
                env.reset()
                np.testing.assert_array_equal(env._data.qpos, original)
                np.testing.assert_array_equal(env._data.ctrl, initial_control)
                self.assertEqual(env.elapsed, 0)
                self.assertFalse(verify(env)[0])

    def test_every_scene_has_reproducible_randomized_reset(self):
        for episode in EPISODES:
            with self.subTest(episode=episode), closing(DroidEnvironment(episode)) as env:
                original = env._data.qpos.copy()
                first = env.reset(seed=17)
                first_physics = env._data.qpos.copy()
                self.assertFalse(np.array_equal(first_physics, original))
                self.assertFalse(verify(env)[0])
                env.grip(True)
                self.assertEqual(env.reset(seed=17), first)
                np.testing.assert_array_equal(env._data.qpos, first_physics)
                env.reset(seed=43)
                self.assertFalse(np.array_equal(env._data.qpos, first_physics))
                self.assertFalse(verify(env)[0])

    def test_discontinuous_pose_is_rejected_even_with_valid_terminal_geometry(self):
        with closing(DroidEnvironment(77)) as env:
            env._data.joint("drawer_slide").qpos[0] = 0
            mujoco.mj_forward(env._model, env._data)
            self.assertTrue(verify_terminal(env)[0])
            success, reason = verify(env)
            self.assertFalse(success)
            self.assertIn("跳变", reason)
            env.wait(.1)
            self.assertIn("跳变", verify(env)[1])
            env.reset()
            self.assertEqual(env.integrity_failure, "")

    def test_agent_has_only_sensor_and_action_tools(self):
        def agent(task, tools):
            self.assertEqual(task, instruction(91))
            self.assertEqual(set(tools), {tool["function"]["name"] for tool in TOOL_SCHEMAS})
            self.assertEqual(set(tools), {"observe", "move_to", "action", "camera"})
            before = execute_tool(tools, "observe")
            self.assertEqual(set(before), {
                "joint_pos", "eef_pos", "eef_quat_xyzw", "gripper_width", "elapsed", "done",
            })
            json.dumps(before, allow_nan=False)
            for name in ("reset", "oracle", "verify", "get_state"):
                self.assertFalse(execute_tool(tools, name)["success"])
            for invalid in ([0] * 6, [0] * 6 + [float("inf")], [True] + [0] * 6, [1.01] + [0] * 6):
                error = execute_tool(tools, "action", {"command": invalid})
                self.assertFalse(error["success"])
                self.assertEqual(execute_tool(tools, "observe"), before)
            after = execute_tool(tools, "action", {"command": [0.4, 0, 0, 0, 0, 0, -1]})
            self.assertGreater(after["elapsed"], before["elapsed"])
            return "任务已完成"

        result, (success, reason) = run_droid_episode(agent, episode=91, seed=17)
        self.assertEqual(result, "任务已完成")
        self.assertFalse(success)
        self.assertTrue(reason)

    def test_existing_closed_loop_motion_skill_controls_the_droid_arm(self):
        env = DroidEnvironment(21)
        self.addCleanup(env.close)
        tools = build_droid_tools(env)
        result = execute_tool(tools, "move_to", {"x": 0.45, "y": 0.0, "z": 0.3})
        self.assertTrue(result["reached"])
        self.assertLess(np.linalg.norm(env.fingertip_pos - (0.45, 0.0, 0.3)), 0.008)

    def test_subprocess_hides_host_methods(self):
        requests = [
            {"name": "observe"},
            {"name": "action", "arguments": {"command": [0] * 7}},
            {"name": "reset"},
            {"name": "verify"},
            {"name": "oracle"},
        ]
        process = subprocess.run(
            [sys.executable, "-B", "-m", "agent.droid_tools", "--episode", "91"],
            input="".join(json.dumps(request) + "\n" for request in requests),
            capture_output=True, check=True, text=True, timeout=30,
        )
        setup, observe, action, *denied = map(json.loads, process.stdout.splitlines())
        self.assertEqual(set(setup), {"instruction", "tools"})
        self.assertEqual(observe["elapsed"], 0)
        self.assertGreater(action["elapsed"], 0)
        self.assertTrue(all(result.get("success") is False for result in denied))

    def test_horizon_stops_steps_and_reset_reopens_episode(self):
        env = DroidEnvironment(60, horizon=0.15)
        self.addCleanup(env.close)
        env.wait(10)
        self.assertAlmostEqual(env.elapsed, 0.15)
        self.assertTrue(env.observe()["done"])
        with self.assertRaises(ValueError):
            env.step([0] * 7)
        self.assertFalse(env.reset()["done"])


if __name__ == "__main__":
    unittest.main()
