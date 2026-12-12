"""Regression cases for DROID tasks where the correct final pose is insufficient."""

import unittest

import mujoco

from evaluation.droid_tasks import run_oracle, verify, verify_terminal
from simulation.droid_environment import DroidEnvironment


class RepairedDroidTasksTest(unittest.TestCase):
    def test_returned_carton_lid_requires_a_physical_open_and_close(self):
        env = DroidEnvironment(82)
        self.addCleanup(env.close)
        closed = env._data.joint("carton_lid_joint").qpos[0]
        self.assertFalse(verify(env)[0])

        run_oracle(env)
        self.assertEqual(verify(env), (True, ""))
        self.assertAlmostEqual(env._data.joint("carton_lid_joint").qpos[0], closed, delta=.12)

        env.reset()
        self.assertFalse(verify(env)[0])
        self.assertNotIn("lid_opened_and_closed", env._events.seen)

    def test_placing_the_tap_at_its_scored_pose_cannot_substitute_for_order(self):
        env = DroidEnvironment(81)
        self.addCleanup(env.close)
        env._data.joint("faucet_joint").qpos[:] = 0
        env._data.joint("faucet_lever_joint").qpos[:] = .53
        mujoco.mj_forward(env._model, env._data)
        self.assertFalse(verify_terminal(env)[0])
        self.assertFalse(verify(env)[0])

    def test_empty_box_does_not_pass_for_a_deformable_towel(self):
        env = DroidEnvironment(50)
        self.addCleanup(env.close)
        self.assertEqual(env._model.nflex, 1)
        self.assertEqual(env._model.flex_vertnum[0], 35)
        env.wait(.6)
        self.assertFalse(verify(env)[0])
