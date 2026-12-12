"""Ground-truth counterexamples for the hand-built DROID tasks."""

import unittest

import mujoco

from evaluation.droid_special_verifier import verify
from simulation.droid_environment import DroidEnvironment


class SpecialDroidVerifierTest(unittest.TestCase):
    def _load(self, episode):
        env = DroidEnvironment(episode)
        self.addCleanup(env.close)
        return env

    def _put_cube_over_cup(self, env, cube):
        # Insert a fixture directly into MuJoCo to exercise the verifier alone.
        data = env._data
        cube_pose = data.joint(f"{cube}_free").qpos
        cube_pose[:3] = data.body("blue_cup").xpos + [0.0, 0.0, 0.110]
        mujoco.mj_forward(env._model, data)

    def test_hovering_above_cup_is_failure_until_bottom_contact(self):
        env = self._load(91)
        self._put_cube_over_cup(env, "yellow_cube")
        self.assertFalse(verify(env)[0])
        env.wait(1.0)
        self.assertTrue(verify(env)[0], verify(env)[1])

    def test_wrong_cube_inside_correct_cup_is_failure(self):
        env = self._load(91)
        self._put_cube_over_cup(env, "green_cube")
        env.wait(1.0)
        self.assertLess(env._data.body("green_cube").xpos[2], 0.035)
        self.assertFalse(verify(env)[0])

    def test_wrong_direction_does_not_count_as_mug_motion(self):
        env = self._load(74)
        env._data.joint("yellow_mug_free").qpos[1] += 0.17
        mujoco.mj_forward(env._model, env._data)
        env.wait(0.5)
        self.assertFalse(verify(env)[0])

    def test_drawer_must_reach_closed_position_and_stop(self):
        env = self._load(77)
        slide = env._data.joint("drawer_slide")
        slide.qpos[0] = -0.024
        self.assertFalse(verify(env)[0])
        slide.qpos[0] = -0.004
        slide.qvel[0] = 0.1
        self.assertFalse(verify(env)[0])
        slide.qvel[0] = 0.0
        self.assertTrue(verify(env)[0], verify(env)[1])


if __name__ == "__main__":
    unittest.main()
