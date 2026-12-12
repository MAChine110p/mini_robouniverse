"""Contact-driven reference motions for the articulated DROID fixtures."""

import math

import numpy as np
from scipy.spatial.transform import Rotation


UP = np.array([0., 0., 1.])


def _gripper_frame(closing, approach):
    closing = np.asarray(closing, dtype=float)
    approach = np.asarray(approach, dtype=float)
    approach = approach / np.linalg.norm(approach)
    closing = closing - approach * np.dot(closing, approach)
    closing = closing / np.linalg.norm(closing)
    return np.column_stack((closing, np.cross(approach, closing), approach))


def _hinge_geometry(env, goal):
    model, data = env._model, env._data
    joint = model.joint(goal.body)
    body = int(joint.bodyid[0])
    start = model.body_geomadr[body]
    geoms = range(start, start + model.body_geomnum[body])
    anchor = data.xanchor[joint.id].copy()
    axis = data.xaxis[joint.id].copy()
    geom = max(geoms, key=lambda index: np.linalg.norm(
        np.cross(axis, data.geom_xpos[index] - anchor)))
    return joint.qposadr[0], model.body(body).name, anchor, axis, data.geom_xpos[geom].copy()


def turn_faucet(env, goal):
    """Grasp the spout and rotate it in small increments about its vertical hinge."""
    address, body, anchor, axis, center = _hinge_geometry(env, goal)
    center += (-.006, 0, .018)
    rotation = _gripper_frame(np.cross(axis, center - anchor), -UP)
    if env.rotation[:, 0] @ rotation[:, 0] < 0:
        rotation[:, :2] *= -1
    env.grip(False)
    if not env.move_pose(center + UP * .11, rotation, tolerance=.012):
        return "faucet_approach"
    if not env.move_pose(center, rotation, tolerance=.012):
        return "faucet_descend"
    env.grip(True)
    if not env.grasped(body):
        return "faucet_grasp"

    radial = env.fingertip_pos - anchor
    rotation = env.rotation
    travel = goal.offset[0] - env._data.qpos[address]
    segments = max(1, math.ceil(abs(travel) / .08))
    stage = "joint_executed"
    for angle in np.linspace(0, travel, segments + 1)[1:]:
        turn = Rotation.from_rotvec(axis * angle).as_matrix()
        if not env.move_pose(anchor + turn @ radial, turn @ rotation, tolerance=.012):
            stage = "faucet_swing"
            break
        if not env.grasped(body):
            stage = "faucet_lost_grasp"
            break
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .08, env.rotation, tolerance=.012)
    env.wait(.30)
    return stage


def open_door(env, goal):
    """Pull a vertical handle, then use the exposed rear face to open farther."""
    address, body, anchor, axis, handle = _hinge_geometry(env, goal)
    data = env._data
    frame = data.body(body).xmat.reshape(3, 3).copy()
    center = handle + frame @ np.array([-.019, 0, .038])
    tilt = np.deg2rad(40)
    approach = frame @ np.array([np.cos(tilt), 0, -np.sin(tilt)])
    jaw = _gripper_frame(frame[:, 1], approach)
    env.grip(False)
    if not env.move_pose(center - approach * .10, jaw, tolerance=.012):
        return "door_approach"
    if not env.move_pose(center, jaw, tolerance=.012):
        return "door_contact"
    env.grip(True)
    if not env.grasped(body):
        return "door_grasp"

    start = data.qpos[address]
    radial = env.fingertip_pos - anchor
    held_frame = env.rotation
    target = goal.offset[0]
    for angle in np.linspace(start, max(target, start - .62), 8)[1:]:
        turn = Rotation.from_rotvec(axis * (angle - start)).as_matrix()
        if not env.move_pose(anchor + turn @ radial, turn @ held_frame, tolerance=.014):
            break
        if not env.grasped(body):
            break

    env.grip(False)
    angle = data.qpos[address]
    if angle <= target + .07:
        env.wait(.25)
        return "joint_executed"
    if angle > -.25:
        return "door_pull"

    # Once the handle clears the frame, approach from the free end. The
    # closing digits contact the rear panel rather than reaching toward the
    # robot base along the wider handle's original arc.
    frame = data.body(body).xmat.reshape(3, 3).copy()
    local_handle = frame.T @ (_hinge_geometry(env, goal)[4] - anchor)
    contact_y = .74 * local_handle[1]
    contact_z = local_handle[2] + .04
    normal = frame[:, 0]
    point = anchor + frame @ np.array([.055, contact_y, contact_z])
    jaw = _gripper_frame(frame[:, 1], -UP)

    env.move_pose(env.fingertip_pos + UP * .16, env.rotation, tolerance=.018)
    if not env.move_pose(point + UP * .15, jaw, tolerance=.018):
        return "door_rear_approach"
    env.grip(True)
    if not env.move_pose(point, jaw, tolerance=.018):
        return "door_rear_contact"
    for push_angle in np.linspace(angle, target - .06, 8)[1:]:
        turn = Rotation.from_rotvec(axis * (push_angle - angle)).as_matrix()
        desired = anchor + turn @ frame @ np.array([.010, contact_y, contact_z])
        env.move_pose(desired, turn @ jaw, tolerance=.018)
    env.move_pose(env.fingertip_pos + normal * .05 + UP * .08, env.rotation, tolerance=.018)
    env.grip(False)
    env.wait(.30)
    return "joint_executed"
