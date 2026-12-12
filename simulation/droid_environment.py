"""Resettable MuJoCo task environment for the existing DROID scenes."""

import math

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from .droid_events import DroidEvents
from .droid_integrity import DroidIntegrity
from .droid_scene import CAMERAS, EPISODES, load_scene


PAD_OFFSET = 0.0147
ACTION_PERIOD = 0.02


class DroidEnvironment:
    """Host-side environment. Only expose selected methods through the agent tools."""

    def __init__(self, episode, *, horizon=75.0):
        if type(episode) is not int or episode not in EPISODES:
            raise ValueError(f"Unknown DROID episode: {episode}")
        if not math.isfinite(horizon) or horizon <= 0:
            raise ValueError("horizon must be a positive number of seconds")
        self.episode = episode
        self.horizon = horizon
        self._model, self._data = load_scene(episode, task_control=True)
        model = self._model
        joints = [model.joint(f"robot0_joint{i}") for i in range(1, 8)]
        self._qadr = np.array([joint.qposadr[0] for joint in joints])
        self._vadr = np.array([joint.dofadr[0] for joint in joints])
        self._arm = np.array([model.actuator(f"robot0_torq_j{i}").id for i in range(1, 8)])
        self._fingers = np.array([model.actuator(f"gripper0_finger_{i}").id for i in (1, 2)])
        self._lo, self._hi = model.actuator_ctrlrange[self._arm].T
        self._site = model.site("gripper0_grip_site").id
        self._pads = tuple(model.geom(f"gripper0_{side}_fingerpad_collision").id
                           for side in ("left", "right"))
        self._tips = tuple({pad, model.geom(f"gripper0_{side}_fingertip_collision").id,
                            model.geom(f"gripper0_{side}_inner_finger_collision").id}
                           for side, pad in zip(("left", "right"), self._pads, strict=True))
        self._free = [int(model.jnt_qposadr[i]) for i in range(model.njnt)
                      if model.jnt_type[i] == mujoco.mjtJoint.mjJNT_FREE]
        self._key = model.key("video_start").id
        self._ik_data = mujoco.MjData(model)
        self._jac_position = np.zeros((3, model.nv))
        self._jac_rotation = np.zeros((3, model.nv))
        self._renderer = None
        self.control_observer = None
        self.reset()

    def reset(self, *, seed=None):
        """Return the nominal setup, or perturb robot joints and free props reproducibly."""
        model, data = self._model, self._data
        mujoco.mj_resetDataKeyframe(model, data, self._key)
        if seed is not None:
            rng = np.random.default_rng(seed)
            data.qpos[self._qadr] = np.clip(
                data.qpos[self._qadr] + rng.uniform(-0.006, 0.006, 7), self._lo, self._hi)
            data.ctrl[self._arm] = data.qpos[self._qadr]
            for address in self._free:
                data.qpos[address:address + 2] += rng.uniform(-0.002, 0.002, 2)
        mujoco.mj_forward(model, data)
        settle_steps = round(0.35 / model.opt.timestep)
        self._start_time = settle_steps * model.opt.timestep
        self._integrity = DroidIntegrity(model, data)
        self._events = None
        self._advance(settle_steps)
        self._start_time = float(data.time)
        if self.episode in {7, 22, 29, 31, 43, 48, 52, 59, 72, 81, 82, 85, 86, 99}:
            self._events = DroidEvents(self)
        self.initial_qpos = data.qpos.copy()
        self.initial_positions = {model.body(i).name: data.xpos[i].copy()
                                  for i in range(model.nbody) if model.body(i).name}
        if self.episode == 74:
            height = model.joint("yellow_mug_free").qposadr[0] + 2
            self._integrity.mug_height_limit = (height, data.qpos[height] + 0.012)
        elif self.episode == 89:
            props = []
            for name in ("clear_bottle_holder", "small_bottle_2", "small_bottle_3"):
                address = model.joint(f"{name}_free").qposadr[0]
                props.append((name, address, self.initial_qpos[address:address + 3]))
            self._integrity.stationary_props = tuple(props)
        return self.observe()

    @property
    def elapsed(self):
        return float(self._data.time - self._start_time)

    @property
    def done(self):
        return self.elapsed >= self.horizon - self._model.opt.timestep / 2

    @property
    def rotation(self):
        return self._data.site_xmat[self._site].reshape(3, 3).copy()

    @property
    def fingertip_pos(self):
        """A rigid TCP at the nominal open-pad midpoint, in world coordinates."""
        return self._data.site_xpos[self._site] - PAD_OFFSET * self.rotation[:, 2]

    @property
    def pad_pos(self):
        return self._data.geom_xpos[list(self._pads)].mean(axis=0)

    @property
    def gripper_width(self):
        left, right = self._data.geom_xpos[list(self._pads)]
        return float(max(0.0, abs((left - right) @ self.rotation[:, 0]) - 0.002))

    def observe(self):
        """Return JSON-compatible robot proprioception without advancing physics."""
        return {
            "joint_pos": self._data.qpos[self._qadr].tolist(),
            "eef_pos": self.fingertip_pos.tolist(),
            "eef_quat_xyzw": Rotation.from_matrix(self.rotation).as_quat().tolist(),
            "gripper_width": self.gripper_width,
            "elapsed": self.elapsed,
            "done": bool(self.done),
        }

    def camera(self, name="overview"):
        """Return an RGB image from one of the recorded camera viewpoints."""
        if name not in CAMERAS:
            raise ValueError(f"Unknown camera: {name}")
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self._model, height=240, width=320)
        self._renderer.update_scene(self._data, camera=name)
        return self._renderer.render().copy()

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None

    @property
    def integrity_failure(self):
        """Return the first recorded physical anomaly for this episode."""
        return self._integrity.check_state(self._data)

    def _advance(self, steps):
        model, data = self._model, self._data
        if steps <= 0:
            return
        before = data.time
        self._integrity.advance(data, steps, self.elapsed, self._events)
        if not np.isclose(data.time - before, steps * model.opt.timestep, atol=1e-8, rtol=0):
            raise RuntimeError("MuJoCo physics time did not advance as requested")
        if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all():
            raise RuntimeError("MuJoCo returned a non-finite state")
        mujoco.mj_forward(model, data)

    def wait(self, seconds):
        """Hold controller targets while advancing simulated time."""
        timestep = self._model.opt.timestep
        steps = round(min(max(0.0, seconds), max(0.0, self.horizon - self.elapsed)) / timestep)
        self._advance(steps)
        if steps > 0 and self.control_observer is not None:
            self.control_observer(
                {"ctrl": self._data.ctrl.tolist(), "physics_steps": steps},
                self.observe(),
            )

    def _solve_ik(self, position, rotation, seed):
        model, scratch = self._model, self._ik_data
        q = seed.copy()
        # The site is 14.7 mm past the TCP along the approach axis.
        target_site = position + PAD_OFFSET * rotation[:, 2]
        for _ in range(45):
            scratch.qpos[self._qadr] = q
            mujoco.mj_kinematics(model, scratch)
            mujoco.mj_comPos(model, scratch)
            xyz_error = target_site - scratch.site_xpos[self._site]
            actual = scratch.site_xmat[self._site].reshape(3, 3)
            rot_error = Rotation.from_matrix(rotation @ actual.T).as_rotvec()
            if np.linalg.norm(xyz_error) < 0.001 and np.linalg.norm(rot_error) < 0.012:
                return q
            mujoco.mj_jacSite(model, scratch, self._jac_position, self._jac_rotation, self._site)
            jac = np.vstack((self._jac_position[:, self._vadr], 0.22 * self._jac_rotation[:, self._vadr]))
            error = np.r_[xyz_error, 0.22 * rot_error]
            delta = jac.T @ np.linalg.solve(jac @ jac.T + 0.000035 * np.eye(6), error)
            q = np.clip(q + np.clip(delta, -0.15, 0.15), self._lo, self._hi)
        return None

    def move_pose(self, position, rotation=None, *, tolerance=0.006, max_steps=160):
        """Servo the TCP along a straight Cartesian segment, optionally rotating the wrist."""
        target = np.asarray(position, dtype=float)
        if target.shape != (3,) or not np.isfinite(target).all():
            raise ValueError("position must contain three finite coordinates")
        start = self.fingertip_pos
        base = self.rotation
        goal = base if rotation is None else np.asarray(rotation, dtype=float)
        if (goal.shape != (3, 3) or not np.isfinite(goal).all()
                or not np.allclose(goal.T @ goal, np.eye(3), atol=1e-5)
                or not np.isclose(np.linalg.det(goal), 1.0, atol=1e-5)):
            raise ValueError("rotation must be a proper 3 by 3 rotation matrix")

        turn = Rotation.from_matrix(goal @ base.T).as_rotvec()
        segments = max(1, math.ceil(np.linalg.norm(target - start) / 0.018),
                       math.ceil(np.linalg.norm(turn) / 0.16))
        steps_per_segment = 4
        if segments * steps_per_segment > max_steps or self.done:
            return False
        q = self._data.qpos[self._qadr].copy()
        for index in range(1, segments + 1):
            fraction = index / segments
            interpolated = Rotation.from_rotvec(fraction * turn).as_matrix() @ base
            q_next = self._solve_ik(start + fraction * (target - start), interpolated, q)
            if q_next is None or self.done:
                return False
            self._data.ctrl[self._arm] = q_next
            self.wait(ACTION_PERIOD * steps_per_segment)
            q = q_next
        self.wait(min(0.80, ACTION_PERIOD * (max_steps - segments * steps_per_segment)))
        delta = Rotation.from_matrix(goal @ self.rotation.T).magnitude()
        return bool(np.linalg.norm(self.fingertip_pos - target) < tolerance and delta < 0.075)

    def step(self, action):
        """Apply [dx,dy,dz,rx,ry,rz,grip] in [-1,1] and return public observation.

        Translation is up to 3 cm per axis, rotation up to 0.12 rad per axis
        as a world-frame rotation vector. Gripper signs are open/hold/close.
        """
        raw = np.asarray(action)
        if (raw.shape != (7,) or raw.dtype.kind not in "iuf"
                or any(isinstance(value, (bool, np.bool_)) for value in action)):
            raise ValueError("action must contain seven real numbers")
        values = raw.astype(float)
        if not np.isfinite(values).all() or np.any(np.abs(values) > 1):
            raise ValueError("action values must be finite and in [-1, 1]")
        if self.done:
            raise ValueError("episode has reached its time limit")
        if values[6] != 0:
            self._data.ctrl[self._fingers] = 0.8 if values[6] > 0 else 0
        if np.any(values[:6]):
            rotation = Rotation.from_rotvec(0.12 * values[3:6]).as_matrix() @ self.rotation
            position = self.fingertip_pos + 0.03 * values[:3]
            q = self._solve_ik(position, rotation, self._data.qpos[self._qadr])
            if q is not None:
                self._data.ctrl[self._arm] = q
        self.wait(ACTION_PERIOD)
        return self.observe()

    def grip(self, close, *, position=None):
        """Set a driver-joint target and wait for contact or motion to settle."""
        target = (0.8 if close else 0.0) if position is None else position
        if not math.isfinite(target) or not 0 <= target <= 0.8:
            raise ValueError("Gripper joint target must be within [0, 0.8] radians")
        self._data.ctrl[self._fingers] = target
        self.wait(0.45)

    def grasped(self, body):
        """Host diagnostic for opposing finger contact with a named body."""
        body_id = self._model.body(body).id
        touched = set()
        for contact in self._data.contact:
            a, b = map(int, contact.geom)
            for index, finger in enumerate(self._tips):
                if ((a in finger and self._model.geom_bodyid[b] == body_id)
                        or (b in finger and self._model.geom_bodyid[a] == body_id)):
                    touched.add(index)
        return len(touched) == 2
