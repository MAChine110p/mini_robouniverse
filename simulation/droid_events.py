"""Record manipulation milestones from the simulator, including transient actions."""

import numpy as np


class DroidEvents:
    def __init__(self, env):
        self.model = env._model
        self.data = env._data
        self.episode = env.episode
        self.seen = set()
        self.stage = 0
        self.rack_contact = False
        self.gripper_sites = {side: {
            self.model.geom(f"gripper0_{side}_{part}_collision").id
            for part in ("fingerpad", "fingertip", "inner_finger")
        } for side in ("left", "right")}
        if self.episode in {48, 99}:
            self.tool, prefix, count = (
                ("red_tool", "dark_grain", 15) if self.episode == 48
                else ("long_spoon", "colored_grain", 24)
            )
            self.grains = np.array([self.model.body(f"{prefix}_{i}").id for i in range(count)])
            self.grain_ids = set(self.grains)
            self.grain_contact_start = None
        if self.episode == 22:
            self.marks = [self.model.geom(f"whiteboard_mark_{i}").id for i in range(6)]
            self.model.geom_rgba[self.marks, 3] = 1
        if self.episode in {52, 81}:
            self.stream = self.model.geom("faucet_stream").id
            self.model.geom_rgba[self.stream, 3] = 0

    def joint(self, name):
        return self.data.joint(name).qpos[0]

    def touching_geoms(self, name):
        """Return active contact geoms outside the named body."""
        pairs = self.data.contact.geom
        active = (self.data.contact.dist <= .001) & (self.data.contact.efc_address >= 0)
        body = self.model.body(name).id
        first, second = pairs[active].T
        return set(second[self.model.geom_bodyid[first] == body]) | set(
            first[self.model.geom_bodyid[second] == body])

    def touches(self, geoms, other):
        return self.model.body(other).id in self.model.geom_bodyid[list(geoms)]

    def held(self, geoms):
        return all(geoms & side for side in self.gripper_sites.values())

    def __call__(self):
        episode = self.episode
        if episode == 7:
            contacts = self.touching_geoms("short_orange_piece")
            if self.held(contacts) and self.touches(contacts, "long_orange_piece"):
                self.seen.add("pieces_touched")
        elif episode in {29, 31, 85}:
            name = {29: "yellow_cylinder", 31: "white_pack", 85: "orange_toy_fruit"}[episode]
            if self.data.body(name).xpos[2] >= .023 and self.held(self.touching_geoms(name)):
                self.seen.add("object_lifted")
        elif episode == 43:
            name = "brown_folded_piece"
            offset = self.data.body(name).xpos - self.data.body("clear_cup").xpos
            if np.linalg.norm(offset[:2]) <= .038 and offset[2] >= .083:
                if self.held(self.touching_geoms(name)):
                    self.seen.add("piece_over_cup")
        elif episode == 22:
            self._wipe()
        elif episode in {48, 99}:
            self._grains()
        elif episode in {52, 81}:
            self._water()
        elif episode == 59 and self.joint("cream_box_button_joint") >= .0025:
            self.seen.add("button_pressed")
        elif episode == 72:
            contacts = self.touching_geoms("yellow_cup")
            relative = self.data.body("yellow_cup").xpos - self.data.body("red_bowl").xpos
            if (self.touches(contacts, "red_bowl") and np.linalg.norm(relative[:2]) < .023
                    and 0 <= relative[2] < .024 and self.data.body("red_bowl").xpos[2] < .035):
                self.seen.add("cup_placed_first")
        elif episode == 82:
            angle = self.joint("carton_lid_joint")
            if angle >= .68:
                self.stage = 1
            if self.stage == 1 and angle <= .12:
                self.seen.add("lid_opened_and_closed")
        elif episode == 86 and self.joint("silver_toaster_lever_joint") <= -.027:
            self.seen.add("lever_pressed")

    def _wipe(self):
        contacts = self.touching_geoms("duster")
        if not (self.held(contacts) and self.touches(contacts, "whiteboard")):
            return
        eraser = self.data.body("duster")
        frame = eraser.xmat.reshape(3, 3)
        if frame[2, 2] < .92:
            return
        local = (self.data.geom_xpos[self.marks] - eraser.xpos) @ frame
        wiped = (np.abs(local[:, 0]) <= .046) & (np.abs(local[:, 1]) <= .022)
        self.model.geom_rgba[np.array(self.marks)[wiped], 3] = 0
        if not self.model.geom_rgba[self.marks, 3].any():
            self.seen.add("board_erased")

    def _grains(self):
        if "grains_moved_with_tool" in self.seen:
            return
        contacts = self.touching_geoms(self.tool)
        if not self.held(contacts):
            self.grain_contact_start = None
            return
        positions = self.data.xpos[self.grains, :2]
        if self.grain_contact_start is None:
            if not self.grain_ids.intersection(self.model.geom_bodyid[list(contacts)]):
                return
            self.grain_contact_start = positions.copy()
        delta = positions - self.grain_contact_start
        if (np.linalg.norm(delta, axis=1) > .016).sum() >= 5:
            self.seen.add("grains_moved_with_tool")

    def _water(self):
        valve = self.joint("faucet_lever_joint")
        self.model.geom_rgba[self.stream, 3] = .62 if valve >= .28 else 0
        if self.episode == 81:
            centered = abs(self.joint("faucet_joint")) <= .10
            if centered and valve <= .10:
                self.stage = 1
            if self.stage == 1 and centered and valve >= .28:
                self.seen.add("tap_centered_then_opened")
            return
        if self.stage == 0 and valve >= .28:
            self.stage = 1
        if self.stage == 1 and valve <= .10:
            self.stage = 2
        rack_contact = self.touches(self.touching_geoms("spoon"), "dish_rack")
        if self.stage == 2 and rack_contact and not self.rack_contact:
            self.seen.add("tap_cycled_then_spoon_placed")
        self.rack_contact = rack_contact
