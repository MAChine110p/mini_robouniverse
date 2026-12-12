"""Ground-truth controls for the procedural DROID container verifier."""

import unittest

import mujoco

from evaluation import droid_tasks
from evaluation.droid_verifier import verify
from simulation.droid_environment import DroidEnvironment


class DroidVerifierTest(unittest.TestCase):
    def setUp(self):
        self.env = DroidEnvironment(2)
        self.addCleanup(self.env.close)

    @staticmethod
    def position_for_drop(env, source, target, offset):
        model, data = env._model, env._data
        address = model.joint(f"{source}_free").qposadr[0]
        data.qpos[address:address + 3] = data.body(target).xpos + offset
        mujoco.mj_forward(model, data)

    def test_requires_target_object_to_settle_in_bowl(self):
        self.assertFalse(verify(self.env)[0])
        self.position_for_drop(self.env, "green_sachet", "gray_bowl", (0, 0, .15))
        self.assertFalse(verify(self.env)[0], "hovering above the opening must fail")
        self.env.wait(1.0)
        self.assertEqual(verify(self.env), (True, ""))
        self.env.reset()
        self.assertFalse(verify(self.env)[0], "reset clears the placement")

    def test_wrong_body_and_exterior_are_rejected(self):
        self.position_for_drop(self.env, "sachet_3", "gray_bowl", (0, 0, .15))
        self.env.wait(1.0)
        self.assertFalse(verify(self.env)[0], "a yellow sachet is not the green task object")
        self.env.reset()
        self.position_for_drop(self.env, "green_sachet", "gray_bowl", (-.16, 0, .15))
        self.env.wait(1.0)
        self.assertFalse(verify(self.env)[0], "a settled object outside the bowl must fail")

    def test_cable_does_not_tunnel_through_box_bottom(self):
        env = DroidEnvironment(26)
        self.addCleanup(env.close)
        for drop_height in (.05, .15, .25):
            with self.subTest(drop_height=drop_height):
                env.reset()
                self.position_for_drop(env, "cable", "storage_bin", (0, 0, drop_height))
                env.wait(1.0)
                self.assertEqual(verify(env), (True, ""))

    def test_white_bottle_must_be_upright_on_appliance(self):
        env = DroidEnvironment(46)
        self.addCleanup(env.close)
        model, data = env._model, env._data
        address = model.joint("white_bottle_free").qposadr[0]
        self.assertFalse(verify(env)[0], "桌面上的白瓶不能通过")

        self.position_for_drop(env, "white_bottle", "black_appliance", (-.045, 0, .180))
        env.wait(.6)
        self.assertEqual(verify(env), (True, ""))

        env.reset()
        self.position_for_drop(env, "white_bottle", "black_appliance", (-.045, 0, .210))
        data.qpos[address + 3:address + 7] = (2 ** -.5, 0, -2 ** -.5, 0)
        mujoco.mj_forward(model, data)
        env.wait(.6)
        self.assertEqual(verify(env), (False, "white_bottle 尚未直立"))

    def test_toaster_requires_bread_supported_in_the_selected_slot(self):
        env = DroidEnvironment(27)
        self.addCleanup(env.close)
        self.assertFalse(verify(env)[0])
        env.wait(4.0)
        self.assertFalse(verify(env)[0], "bread stays in the glass dish without action")

        for offset, succeeds in [((-.035, 0, .16), True),
                                 ((.035, 0, .16), False),
                                 ((0, 0, .16), False)]:
            with self.subTest(offset=offset):
                env.reset()
                self.position_for_drop(env, "bread_slice", "toaster", offset)
                self.assertFalse(verify(env)[0], "hovering above either slot must fail")
                env.wait(1.0)
                self.assertEqual(verify(env)[0], succeeds)

    def test_toaster_oracle_completes_without_invalid_contacts(self):
        env = DroidEnvironment(27)
        self.addCleanup(env.close)
        droid_tasks.run_oracle(env)
        self.assertEqual(droid_tasks.verify(env), (True, ""))

    def test_yellow_box_must_settle_inside_white_box(self):
        env = DroidEnvironment(9)
        self.addCleanup(env.close)
        self.position_for_drop(env, "yellow_box", "white_box", (-.136, 0, .15))
        env.wait(1.0)
        self.assertFalse(verify(env)[0], "a box resting beside the target must fail")

        env.reset()
        self.position_for_drop(env, "yellow_box", "white_box", (0, 0, .15))
        self.assertFalse(verify(env)[0], "a box hovering above the opening must fail")
        env.wait(1.0)
        self.assertEqual(verify(env), (True, ""))


if __name__ == "__main__":
    unittest.main()
