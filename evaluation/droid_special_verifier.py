"""Ground-truth checks for the six DROID scenes with hand-built geometry."""

import mujoco
import numpy as np


_RECEPTACLES = {
    # Object, container, supporting geom, interior at the rim (metres), rim height.
    0: ("marker", "pot", "pot_bottom", (0.067,), 0.083),
    60: ("green_block", "bowl", "bowl_bottom", (0.060,), 0.049),
    66: ("orange_toy", "wooden_box", "box_bottom", (0.115, 0.067), 0.087),
    91: ("yellow_cube", "blue_cup", "cup_bottom", (0.030,), 0.073),
}

# End-to-end translation of the mug in the video, expressed in the scene frame.
_MUG_FORWARD = np.array([-0.95, 0.31])
_MUG_FORWARD /= np.linalg.norm(_MUG_FORWARD)


def _touches(model, data, body, support):
    support_id = model.geom(support).id
    for pair in data.contact:
        first, second = pair.geom
        if pair.efc_address < 0:
            continue
        if (first == support_id and model.geom_bodyid[second] == body
                or second == support_id and model.geom_bodyid[first] == body):
            return True
    return False


def _settled(model, data, body):
    velocity = np.zeros(6)
    mujoco.mj_objectVelocity(model, data, mujoco.mjtObj.mjOBJ_BODY, body, velocity, 0)
    return np.linalg.norm(velocity[3:]) < 0.025 and np.linalg.norm(velocity[:3]) < 0.6


def _touches_gripper(model, data, body):
    for pair in data.contact:
        if pair.efc_address < 0:
            continue
        first, second = pair.geom
        if (model.geom_bodyid[first] == body and model.geom(second).name.startswith("gripper0_")
                or model.geom_bodyid[second] == body and model.geom(first).name.startswith("gripper0_")):
            return True
    return False


def _collision_points(model, data, body, frame):
    """Sample the physical object's outline in the container's local frame."""
    lab_to_frame = frame.xmat.reshape(3, 3).T
    for index in range(model.body_geomadr[body], model.body_geomadr[body] + model.body_geomnum[body]):
        if not (model.geom_contype[index] or model.geom_conaffinity[index]):
            continue
        x, y, z = model.geom_size[index]
        kind = model.geom_type[index]
        if kind == mujoco.mjtGeom.mjGEOM_BOX:
            points = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        elif kind == mujoco.mjtGeom.mjGEOM_CYLINDER:
            angles = np.arange(16) * (np.pi / 8)
            points = [(x * np.cos(angle), x * np.sin(angle), dz) for dz in (-y, y) for angle in angles]
        elif kind == mujoco.mjtGeom.mjGEOM_ELLIPSOID:
            points = [(x, 0, 0), (-x, 0, 0), (0, y, 0), (0, -y, 0), (0, 0, z), (0, 0, -z)]
        elif kind == mujoco.mjtGeom.mjGEOM_CAPSULE:
            points = [(dx, dy, dz) for dx, dy in ((x, 0), (-x, 0), (0, x), (0, -x))
                      for dz in (-y, y)] + [(0, 0, -y - x), (0, 0, y + x)]
        else:
            raise ValueError(f"未为碰撞几何 {model.geom(index).name} 实现轮廓检查")
        world = np.asarray(points) @ data.geom_xmat[index].reshape(3, 3).T + data.geom_xpos[index]
        yield (world - frame.xpos) @ lab_to_frame.T


def verify(env):
    """Check current contacts, geometry and motion independently from the controller."""
    model, data = env._model, env._data
    if env.episode == 77:
        slide = data.joint("drawer_slide")
        if abs(float(slide.qpos[0])) > 0.012:
            return False, f"抽屉仍打开 {abs(float(slide.qpos[0])):.3f} 米"
        if abs(float(slide.qvel[0])) > 0.02:
            return False, "抽屉尚未静止"
        return True, ""
    if env.episode == 74:
        mug = data.body("yellow_mug")
        mug_id = model.body("yellow_mug").id
        start = model.joint("yellow_mug_free").qposadr[0]
        delta = mug.xpos[:2] - env.initial_qpos[start:start + 2]
        distance = delta @ _MUG_FORWARD
        lateral = np.linalg.norm(delta - distance * _MUG_FORWARD)
        if not (0.13 <= distance <= 0.30 and lateral <= 0.065):
            return False, f"杯子沿视频方向移动 {distance:.3f} 米，横向偏差 {lateral:.3f} 米"
        if mug.xmat.reshape(3, 3)[2, 2] < 0.95:
            return False, "杯身已倾倒"
        if _touches_gripper(model, data, mug_id):
            return False, "夹爪尚未离开杯子"
        if not _touches(model, data, mug_id, "worktable") or not _settled(model, data, mug_id):
            return False, "杯子尚未在桌面静止"
        return True, ""

    subject, receptacle, support, dimensions, rim = _RECEPTACLES[env.episode]
    body = model.body(subject).id
    frame = data.body(receptacle)
    if frame.xmat.reshape(3, 3)[2, 2] < 0.90:
        return False, f"{receptacle} 已倾倒"
    if _touches_gripper(model, data, body):
        return False, f"夹爪尚未离开 {subject}"
    if not _touches(model, data, body, support):
        return False, f"{subject} 尚未接触 {receptacle} 内底"
    points = np.concatenate(tuple(_collision_points(model, data, body, frame)))
    if len(dimensions) == 1:
        outside = np.max(np.linalg.norm(points[:, :2], axis=1)) > dimensions[0] + 0.002
    else:
        outside = (np.abs(points[:, :2]) > np.asarray(dimensions) + 0.002).any()
    if outside or points[:, 2].max() > rim + 0.004:
        return False, f"{subject} 的碰撞轮廓超出 {receptacle} 内部"
    if not _settled(model, data, body) or not _settled(model, data, model.body(receptacle).id):
        return False, f"{subject} 或 {receptacle} 尚未静止"
    return True, ""
