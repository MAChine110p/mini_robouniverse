"""Check physical continuity and collision depth throughout a DROID rollout."""

import mujoco
import numpy as np


def _box_overlap(model, data, first, second):
    """Recheck box contacts against all separating axes before rejecting a rollout."""
    a, b = (data.geom_xmat[geom].reshape(3, 3).T for geom in (first, second))
    cross = np.cross(a[:, None], b[None, :]).reshape(-1, 3)
    directions = np.vstack((a, b, cross))
    lengths = np.linalg.norm(directions, axis=1)
    valid = lengths > 1e-8
    axes = directions[valid] / lengths[valid, None]
    radius_a = np.abs(axes @ a.T) @ model.geom_size[first]
    radius_b = np.abs(axes @ b.T) @ model.geom_size[second]
    separation = np.abs(axes @ (data.geom_xpos[second] - data.geom_xpos[first]))
    return float(np.min(radius_a + radius_b - separation))


class DroidIntegrity:
    def __init__(self, model, data):
        self._model = model
        self._expected = data.qpos.copy()
        self._expected_velocity = data.qvel.copy()
        self._expected_time = float(data.time)
        self._deep_since = {}
        self.mug_height_limit = None
        self.stationary_props = ()
        self.reason = ""

    def check_state(self, data):
        if not self.reason and (data.time != self._expected_time
                                or not np.array_equal(data.qpos, self._expected)
                                or not np.array_equal(data.qvel, self._expected_velocity)):
            self.reason = "物理时间、位姿或速度在积分步骤之外发生跳变"
        return self.reason

    def check_contacts(self, data, elapsed):
        if self.reason:
            return
        contacts = data.contact
        still_deep = {}
        model = self._model
        for index in np.flatnonzero((contacts.dist <= -.005) & (contacts.efc_address >= 0)):
            first, second = sorted(map(int, contacts.geom[index]))
            if first < 0:
                if self._check_flex_contact(contacts, index, elapsed, still_deep):
                    return
                continue
            if model.geom_bodyid[first] == model.geom_bodyid[second]:
                continue
            pair = (first, second)
            depth = -float(contacts.dist[index])
            box = mujoco.mjtGeom.mjGEOM_BOX
            if model.geom_type[first] == model.geom_type[second] == box:
                depth = _box_overlap(model, data, first, second)
                if depth < .005:
                    continue
            since = self._deep_since.get(pair, elapsed)
            still_deep[pair] = since
            if depth >= .012 or elapsed - since >= .020 - 1e-9:
                names = [model.geom(geom).name
                         or f"{model.body(model.geom_bodyid[geom]).name or 'world'}#{geom}"
                         for geom in pair]
                self.reason = f"{elapsed:.3f}s 穿模 {depth * 1000:.1f} mm（{' / '.join(names)}）"
                return
        self._deep_since = still_deep

    def _check_flex_contact(self, contacts, index, elapsed, still_deep):
        # MuJoCo encodes a flex participant as geom == -1. Keep the same
        # collision limits for cloth against rigid objects and itself.
        contact = contacts[index]
        if max(contact.flex) < 0:
            return False
        pair = tuple(sorted((int(g), int(f)) for g, f in zip(contact.geom, contact.flex)))
        since = self._deep_since.get(pair, elapsed)
        still_deep[pair] = since
        if contact.dist > -.012 and elapsed - since < .020 - 1e-9:
            return False
        self.reason = f"{elapsed:.3f}s 柔性物体穿入 {-contact.dist * 1000:.1f} mm"
        return True

    def advance(self, data, steps, elapsed, on_step=None):
        self.check_state(data)
        timestep = self._model.opt.timestep
        for index in range(steps):
            previous_time = float(data.time)
            mujoco.mj_step(self._model, data)
            if not self.reason and abs(data.time - previous_time - timestep) > 1e-8:
                self.reason = "MuJoCo 积分时物理时间发生跳变"
            time = elapsed + index * timestep
            self.check_contacts(data, time)
            if not self.reason:
                self._check_task_motion(data, time + timestep)
                if on_step is not None:
                    on_step()
        self._expected[:] = data.qpos
        self._expected_velocity[:] = data.qvel
        self._expected_time = float(data.time)

    def _check_task_motion(self, data, elapsed):
        if self.mug_height_limit is not None:
            address, limit = self.mug_height_limit
            if data.qpos[address] > limit:
                self.reason = f"{elapsed:.3f}s 杯子抬离桌面超过 12 mm"
                return
        for name, address, initial in self.stationary_props:
            shift = data.qpos[address:address + 3] - initial
            if shift @ shift > .015 ** 2:
                self.reason = f"{elapsed:.3f}s 取瓶时 {name} 被连带移动超过 15 mm"
                return
