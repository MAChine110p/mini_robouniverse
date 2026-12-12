"""Privileged reference motions for the existing procedural DROID layouts."""

import math

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from simulation.droid_video_layouts import LAYOUTS


UP = np.array([0., 0., 1.])
ROUND_VESSELS = {"bowl", "cup", "mug", "pot"}
TALL_SOLIDS = {"bottle", "can", "upright_pen"}
THIN_OBJECTS = {"paper", "pen", "spoon", "fork", "brush", "packet", "disc", "scoop_spoon"}
# Fixture clearances measured from the represented props, in metres.
GRASP_Z_OFFSETS = {25: .010, 70: -.011, 89: .024}
NARROW_APPROACH = {4, 25, 30, 43, 95, 98}


def _frame(closing, approach=-UP):
    approach = np.asarray(approach, dtype=float)
    approach /= np.linalg.norm(approach)
    closing = np.asarray(closing, dtype=float) - approach * np.dot(closing, approach)
    closing /= np.linalg.norm(closing)
    return np.column_stack((closing, np.cross(approach, closing), approach))


def _move(env, point, rotation, *, tolerance=.012, max_steps=160):
    if env.move_pose(point, rotation, tolerance=tolerance, max_steps=max_steps):
        return True
    env.wait(.25)
    if np.linalg.norm(point - env.fingertip_pos) >= tolerance:
        return False
    return Rotation.from_matrix(rotation @ env.rotation.T).magnitude() < .12


def _parts(env, name):
    """Return world centers and oriented collision boxes of a single body."""
    model, data = env._model, env._data
    body = model.body(name)
    for geom in range(body.geomadr[0], body.geomadr[0] + body.geomnum[0]):
        if not (model.geom_contype[geom] or model.geom_conaffinity[geom]):
            continue
        rotation = data.geom_xmat[geom].reshape(3, 3)
        center = data.geom_xpos[geom] + rotation @ model.geom_aabb[geom, :3]
        yield geom, center, rotation, model.geom_aabb[geom, 3:]


def _bounds(parts):
    low, high = [], []
    for _, center, rotation, half_size in parts:
        radius = np.abs(rotation) @ half_size
        low.append(center - radius)
        high.append(center + radius)
    return np.min(low, axis=0), np.max(high, axis=0)


def _local_to_world(env, name, local):
    body = env._data.body(name)
    return body.xpos + body.xmat.reshape(3, 3) @ local


def _prop(episode, name):
    return next((prop for prop in LAYOUTS[episode][3] if prop[1] == name), None)


def _grasp_candidates(env, goal, attempt):
    body = env._data.body(goal.body)
    prop = _prop(env.episode, goal.body)
    kind = prop[0] if prop else ""
    parts = list(_parts(env, goal.body))
    low, high = _bounds(parts)
    center = (low + high) / 2
    rotation = body.xmat.reshape(3, 3)
    if env.episode == 27:
        # The slice stands on its edge. Keep it upright from tray to slot.
        center[2] = high[2] + (0.006, 0.010, 0.002)[attempt // 2]
        yield center, rotation[:, 2].copy()
        return
    axes = rotation[:, :2].copy()
    axes[2] = 0
    axes /= np.maximum(np.linalg.norm(axes, axis=0), 1e-8)
    if kind in ROUND_VESSELS and prop[6][0] >= 0.029 and goal.grasp is None:
        angle = (math.pi, -math.pi / 2, math.pi / 2, 0)[attempt % 4]
        direction = rotation @ np.array([math.cos(angle), math.sin(angle), 0])
        point = body.xpos + direction * (prop[6][0] - 0.003)
        point[2] = high[2] + (0.010 if attempt < 4 else 0.002)
        yield point, direction
        return
    if kind == "lid":
        _, knob, _, _ = max(parts, key=lambda geom: geom[1][2])
        yield knob + UP * (0.016, 0.010, 0.022)[attempt // 2], axes[:, attempt % 2]
        return

    if goal.grasp is not None:
        center = _local_to_world(env, goal.body, np.asarray(goal.grasp))
    elif kind in TALL_SOLIDS | THIN_OBJECTS:
        # A bottle is held below its cap. Long tools are narrower at the shaft.
        _, core, _, _ = parts[0]
        center = core.copy()
        if kind in TALL_SOLIDS:
            center[2] = low[2] + (high[2] - low[2]) * 0.60
        elif kind in {"spoon", "fork", "brush"}:
            center -= axes[:, 0] * 0.018
    elif kind == "duck":
        center = parts[0][1].copy()
    elif kind == "disc" and prop[6][0] >= .041:
        # Pinch along a shorter chord of a wider, low disc.
        center += axes[:, 0] * prop[6][0] * (0.53 if attempt < 4 else -0.53)
    elif prop and kind in {"bag", "plush", "mouse", "cable", "fruit", "zip_bag"}:
        # A rounded prop wider than the jaws can be held near an end.
        half_length, half_width, half_height = prop[6]
        if min(half_length, half_width) > 0.039:
            major = 0 if half_length >= half_width else 1
            fraction = (0.63, 0.76, 0.66)[attempt // 2]
            fraction *= -1 if attempt % 2 else 1
            center += axes[:, major] * prop[6][major] * fraction
            center[2] += half_height * (math.sqrt(1 - fraction**2) - 1) * .5

    if goal.grasp is None:
        # The fingertips travel down as the Robotiq closes. Leave clearance
        # over the support while the lower ends of the pads reach thin props.
        center[2] = max(center[2] + 0.010, low[2] + 0.030)
    else:
        center[2] += 0.012
    center[2] += (0.000, -0.004, 0.007)[attempt // 2]
    center[2] += GRASP_Z_OFFSETS.get(env.episode, 0.)

    short_axis = 1 if not prop or prop[6][0] >= prop[6][1] else 0
    long_axis = 1 - short_axis
    closing = axes[:, short_axis]
    if attempt % 2:
        if prop and prop[6][long_axis] <= 0.043:
            closing = axes[:, long_axis]
        else:
            closing = .95 * closing + .31 * axes[:, long_axis]
    if np.linalg.norm(closing) < 0.5:
        closing = np.array([1., 0., 0.])
    yield center, closing


def _target_support(env, xy, exclude):
    """Use only the original table's horizontal collision geometry."""
    x, y = xy
    model, data = env._model, env._data
    levels = []
    for geom in np.flatnonzero(model.geom_bodyid == 0):
        shape = model.geom_type[geom]
        if shape == mujoco.mjtGeom.mjGEOM_PLANE:
            levels.append(data.geom_xpos[geom, 2])
            continue
        if shape not in (mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER):
            continue
        rotation = data.geom_xmat[geom].reshape(3, 3)
        center = data.geom_xpos[geom]
        size = model.geom_size[geom]
        if abs(rotation[2, 2]) < .99 or center[2] > 0.04:
            continue
        local_xy = rotation[:2, :2].T @ (np.array([x, y]) - center[:2])
        if shape == mujoco.mjtGeom.mjGEOM_CYLINDER:
            if np.linalg.norm(local_xy) <= size[0]:
                levels.append(center[2] + size[1])
        elif (np.abs(local_xy) <= size[:2]).all():
            levels.append(center[2] + size[2])
    if not levels:
        return _bounds(list(_parts(env, exclude)))[0][2]
    return max(levels)


def _release_point(env, goal):
    """Plan a body-origin target above the requested support or opening."""
    data = env._data
    current = data.body(goal.body).xpos.copy()
    low, _ = _bounds(list(_parts(env, goal.body)))
    bottom_clearance = current[2] - low[2]
    offset = np.asarray(goal.offset)
    if goal.kind == "move":
        joint = int(env._model.body(goal.body).jntadr[0])
        address = env._model.jnt_qposadr[joint]
        start = env.initial_qpos[address:address + 3]
        position = start + offset
    elif goal.kind == "table":
        position = offset.copy().astype(float)
    else:
        position = _local_to_world(env, goal.target, offset)
    if goal.kind == "inside":
        target_prop = _prop(env.episode, goal.target)
        if target_prop:
            rim = data.body(goal.target).xpos[2] + target_prop[6][2]
        elif goal.target == "sink":
            rim = 0.01
        else:
            rim = _bounds(list(_parts(env, goal.target)))[1][2]
        # Release above the rim so the open fingers do not catch the walls.
        position[2] = rim + bottom_clearance + 0.010
        if env.episode == 52:
            position[2] -= .023
        if env.episode == 27:
            # An upright slice can enter the slot before its top reaches the jaws.
            position[2] -= .022
    elif goal.kind == "on":
        surface = position[2] if offset[2] else _bounds(list(_parts(env, goal.target)))[1][2]
        position[2] = surface + bottom_clearance + 0.005
    else:
        position[2] = _target_support(env, position[:2], goal.body) + bottom_clearance + 0.006
    return position


def _pick(env, goal):
    """Retry a bilateral grasp with different object-relative wrist angles."""
    stable_pos = env._data.body(goal.body).xpos.copy()
    stage = "approach"
    for attempt in range(6):
        env.grip(False)
        point, closing = next(_grasp_candidates(env, goal, attempt))
        current_x = env._data.site("gripper0_grip_site").xmat.reshape(3, 3)[:, 0]
        if np.dot(current_x, closing) < 0:
            closing = -closing
        clearance = .115
        approach = -UP
        if point[0] > .79:
            approach = np.array([.38, 0., -1.])
            clearance = .075
        rotation = _frame(closing, approach)
        above = point + UP * clearance
        if not _move(env, above, rotation, tolerance=.020):
            stage = "approach"
            continue
        # The target can settle or move when the arm approaches.
        new_point, _ = next(_grasp_candidates(env, goal, attempt))
        if env.episode in NARROW_APPROACH:
            env.grip(False, position=(.25, .36, .44)[attempt // 2])
            new_point[2] += .005
        if not _move(env, new_point, rotation):
            stage = "descend"
            continue
        env.grip(True)
        if not env.grasped(goal.body):
            stage = "grasp"
            env.grip(False)
            _move(env, above, rotation)
            continue
        lift = new_point + UP * max(0.095, goal.threshold + 0.035 if goal.kind == "grasp" else 0.)
        reached = _move(env, lift, rotation, tolerance=.018)
        lifted = env._data.body(goal.body).xpos[2] > stable_pos[2] + 0.040
        if lifted and env.grasped(goal.body):
            return "picked", rotation
        stage = "lost_grasp" if reached else "lift"
    return stage, None


def _transfer(env, goal):
    stage, rotation = _pick(env, goal)
    if rotation is None or goal.kind == "grasp":
        return stage
    if env.episode == 15 and goal.target == "pantry":
        return _place_in_pantry(env, goal, rotation)
    body = env._data.body(goal.body)
    if goal.kind == "carry":
        target = env.fingertip_pos.copy()
        remaining = env.initial_positions[goal.body][:2] + np.asarray(goal.offset[:2]) - body.xpos[:2]
        target[:2] += remaining
        return "picked" if _move(env, target, rotation, tolerance=.020) else "carry"
    if goal.kind == "turn":
        turn = Rotation.from_rotvec(np.array([0., 0., goal.offset[2]])).as_matrix()
        target = body.xpos.copy() + (0, 0, .025)
        wrist = turn @ rotation
        if not _move(env, env.fingertip_pos + UP * .025, wrist, tolerance=.019):
            return "turn"
        target[:2] = env.initial_positions[goal.body][:2]
        target[2] = env.initial_positions[goal.body][2] + .011
        _move(env, target + env.fingertip_pos - body.xpos, wrist, tolerance=.015)
        env.grip(False)
        env.move_pose(env.fingertip_pos + UP * .08, wrist)
        env.wait(.85)
        return "released"
    if env.episode == 43:
        cup = env._data.body("clear_cup").xpos
        above_cup = cup + UP * .14 + env.fingertip_pos - body.xpos
        if not _move(env, above_cup, rotation, tolerance=.019):
            return "carry_over_cup"
    fitted_target = _release_point(env, goal)
    prop = _prop(env.episode, goal.body)
    if prop and (goal.kind == "inside" and prop[0] == "pen"
                 or goal.kind == "table" and prop[0] == "upright_pen"):
        rotation = _turn_pen(env, goal.body, rotation, fitted_target)
        if rotation is None:
            return "orient_marker"
        fitted_target = _release_point(env, goal)
    release = fitted_target + env.fingertip_pos - body.xpos
    if env.episode == 52:
        # Lift the spoon above the basin walls before traversing sideways.
        _move(env, env.fingertip_pos + UP * .23, rotation, tolerance=.018)
    above = release.copy()
    above[2] = max(env.fingertip_pos[2], release[2] + 0.075)
    if not _carry(env, goal, above, rotation):
        return "carry"
    # Estimate the offset again after the object has been carried.
    release = _release_point(env, goal) + env.fingertip_pos - body.xpos
    arrived = _move(env, release, rotation)
    if not arrived and np.linalg.norm(body.xpos - fitted_target) > .023:
        return "lower"
    env.grip(False)
    _move(env, above, rotation)
    env.wait(1.0)
    return "released"


def _place_in_pantry(env, goal, rotation):
    """Bring the cup in through the front of the shelf below the upper board."""
    body = env._data.body(goal.body)
    pantry = env._data.body(goal.target)
    depth = _prop(env.episode, goal.target)[6][0]
    # Leave room for the cup's low edge while its base is tilted.
    release = _release_point(env, goal) + UP * .016
    entrance = release.copy()
    entrance[0] = pantry.xpos[0] - depth - .070
    staging = entrance + UP * .040
    if not _move(env, staging + env.fingertip_pos - body.xpos, rotation, tolerance=.018,
                 max_steps=200) or not env.grasped(goal.body):
        return "pantry_approach"

    turn = Rotation.from_euler("y", -30, degrees=True).as_matrix()
    tilted = turn @ rotation
    grip_offset = turn @ (env.fingertip_pos - body.xpos)
    if not _move(env, entrance + grip_offset, tilted, tolerance=.016,
                 max_steps=200) or not env.grasped(goal.body):
        return "pantry_alignment"
    grip_offset = env.fingertip_pos - body.xpos
    if not _move(env, release + grip_offset, tilted, tolerance=.014,
                 max_steps=200) or not env.grasped(goal.body):
        return "pantry_insertion"

    withdraw = env.fingertip_pos - np.array([.15, 0., 0.])
    env.grip(False)
    if not _move(env, withdraw, tilted, tolerance=.016):
        return "pantry_withdrawal"
    env.wait(1.0)
    return "released"


def _carry(env, goal, above, rotation):
    start = env.fingertip_pos.copy()
    segments = (math.ceil(np.linalg.norm(above - start) / .070)
                if env.episode in {2, 25, 26, 70, 84} else 1)
    for portion in np.linspace(0, 1, max(1, segments) + 1)[1:]:
        if not _move(env, start + portion * (above - start), rotation, tolerance=.024):
            return False
        if not env.grasped(goal.body):
            env.wait(.18)
            if not env.grasped(goal.body):
                return False
    return True


def _turn_pen(env, body, rotation, target):
    start = env.fingertip_pos
    staging = np.array([max(.32, min(.49, start[0])), 0.6 * start[1], max(.19, start[2] + .04)])
    if not _move(env, staging, rotation, tolerance=.019):
        return None
    # Test candidate arm configurations on the IK scratch data. Keep wrist
    # rotation about the clamping axis so the pen can stay between the jaws.
    angles = np.radians([57., -57., 67., -67., 50., -50., 75., -75.])
    q_start = env._data.qpos[env._qadr]
    for angle in angles:
        tilted = rotation @ Rotation.from_rotvec([angle, 0., 0.]).as_matrix()
        q_tilted = env._solve_ik(staging, tilted, q_start)
        if q_tilted is None or env._solve_ik(target + UP * .060, tilted, q_tilted) is None:
            continue
        if _move(env, staging, tilted, tolerance=.018) and env.grasped(body):
            return tilted
    return None


def _slide(env, goal):
    """Translate a supported rigid prop by pushing against its trailing edge."""
    data = env._data
    body = data.body(goal.body)
    parts = list(_parts(env, goal.body))
    low, high = _bounds(parts)
    center = (low + high) / 2
    destination = _release_point(env, goal)
    translation = destination[:2] - body.xpos[:2]
    distance = np.linalg.norm(translation)
    if distance < 1e-4:
        return "slide_no_travel"
    direction = np.r_[translation / distance, 0.]
    padding = max(np.dot(center - surface, direction) + np.abs(direction @ rotation) @ radius
                  for _, surface, rotation, radius in parts)
    center[2] = max(center[2] + .013, low[2] + .033)
    if env.episode == 20:
        center[2] += .012
    start = center - direction * (padding + .060)
    approach = np.array([.55, 0., -1.]) if start[0] > .79 or start[0] < .24 else -UP
    jaw = _frame(np.cross(UP, direction), approach)
    env.grip(True)
    if not _move(env, start + UP * .10, jaw, tolerance=.020):
        return "slide_approach"
    if not _move(env, start, jaw, tolerance=.018):
        return "slide_precontact"
    # Short waypoints curb acceleration and allow the prop to slide smoothly.
    for advance in np.linspace(0, distance + .058, math.ceil((distance + .058) / .025) + 1)[1:]:
        env.move_pose(start + direction * advance, jaw, tolerance=.010, max_steps=25)
    _move(env, env.fingertip_pos + UP * .10, jaw)
    env.wait(.30)
    return "slid"


def _joint(env, goal):
    """Apply force through the gripper to a slide or revolute joint."""
    model, data = env._model, env._data
    joint = model.joint(goal.body)
    address = int(joint.qposadr[0])
    body = model.body(int(joint.bodyid[0])).name
    axis = data.xaxis[joint.id].copy()
    anchor = data.xanchor[joint.id].copy()
    initial = data.qpos[address]
    desired = float(goal.offset[0])
    delta = desired - initial
    if goal.handle:
        contact = data.geom(goal.handle).xpos.copy()
    else:
        parts = list(_parts(env, body))
        contact = max(parts, key=lambda item: np.linalg.norm(np.cross(axis, item[1] - anchor)))[1].copy()

    if joint.type[0] == mujoco.mjtJoint.mjJNT_SLIDE:
        direction = np.sign(delta) * axis
        points = [contact + direction * travel for travel in (0., abs(delta))]
    else:
        radial = contact - anchor
        unit = np.r_[math.cos(delta / 2), axis * math.sin(delta / 2)]
        direction = np.sign(delta) * np.cross(axis, radial)
        direction /= np.linalg.norm(direction)
        rotation = np.empty(9)
        mujoco.mju_quat2Mat(rotation, unit)
        final = anchor + rotation.reshape(3, 3) @ radial
        points = [contact, final]

    # Close the fingers to present a compact surface for a direct push.
    horizontal = np.linalg.norm(direction[:2]) > 0.5
    closing = np.array([-direction[1], direction[0], 0.]) if horizontal else np.array([1., 0., 0.])
    jaw = _frame(closing, np.array([.40, 0., -1.]) if env.episode == 93 else -UP)
    env.grip(True)
    start = points[0] - direction * (0.060 if horizontal else 0.050)
    if horizontal and not _move(env, start + UP * 0.072, jaw, tolerance=.020):
        return "joint_approach"
    if not _move(env, start, jaw, tolerance=.020):
        if abs(data.qpos[address] - desired) <= goal.threshold:
            return "joint_executed"
        return "joint_precontact"
    if not horizontal and abs(delta) < .02:
        for travel in np.arange(.004, .064, .004):
            env.move_pose(start + direction * travel, jaw, tolerance=.010, max_steps=35)
            if abs(data.qpos[address] - desired) <= goal.threshold:
                return "joint_executed"
        return "joint_travel"
    for point in points[1:]:
        goal_point = point + direction * (0.008 if horizontal else 0.014)
        # When pressing a switch or button the obstacle may stop the tip early.
        env.move_pose(goal_point, jaw, tolerance=0.014, max_steps=70)
    env.wait(0.12)
    return "joint_executed"


def _open_door(env, goal):
    """Pinch the refrigerator handle and follow its revolute trajectory."""
    model, data = env._model, env._data
    joint = model.joint(goal.body)
    body = model.body(int(joint.bodyid[0])).name
    _, handle, _, _ = max(_parts(env, body),
                          key=lambda part: np.linalg.norm(part[1] - data.xanchor[joint.id]))
    axis = data.xaxis[joint.id].copy()
    anchor = data.xanchor[joint.id].copy()
    toward_appliance = data.body(body).xmat.reshape(3, 3)[:, 0].copy()
    closing = np.cross(axis, toward_appliance)
    rotation = _frame(closing, toward_appliance)
    env.grip(False)
    approach = handle - toward_appliance * .105
    approach[2] += .050
    if not _move(env, approach, rotation, tolerance=.024):
        return "door_approach"
    if not _move(env, handle - toward_appliance * .015, rotation):
        return "door_handle"
    env.grip(True)
    if not env.grasped(body):
        return "door_grasp"
    offset = env.fingertip_pos - anchor
    address = int(joint.qposadr[0])
    delta = goal.offset[0] - data.qpos[address]
    for angle in np.linspace(0, delta, 13)[1:]:
        turn = Rotation.from_rotvec(axis * angle).as_matrix()
        if not _move(env, anchor + turn @ offset, turn @ rotation, tolerance=.022):
            return "door_pull"
    env.grip(False)
    return "joint_executed"


def run_oracle(env, task=None):
    """Execute task using only actuator-driven arm and gripper motions."""
    if task is None:
        task = _task(env)
    if not task.goals:
        return "unsupported"
    stage = "no_action"
    env.wait(0.25)
    if env.episode in {7, 22, 48, 52, 59, 72, 81, 82, 86, 87, 99}:
        from .droid_repair_oracle import run_fixture_reference

        return run_fixture_reference(env, task)
    for goal in task.goals:
        if env.episode == 47 and goal.body == "blue_item":
            continue  # The pen is carried inside the packaging.
        if goal.kind in {"cloth_inside", "cloth_fold"}:
            from .droid_repair_oracle import handle_cloth

            stage = handle_cloth(env, goal)
        elif goal.kind == "joint":
            stage = _open_door(env, goal) if env.episode == 94 else _joint(env, goal)
        elif env.episode in {17, 20, 38}:
            stage = _slide(env, goal)
        else:
            stage = _transfer(env, goal)
            if env.episode == 85 and goal.kind == "move" and stage == "carry":
                env.grip(False)
                env.move_pose(env.fingertip_pos + UP * .10, env.rotation)
                env.wait(1.7)
                return "released"
            if goal.kind == "move" and stage in {"approach", "descend", "grasp", "lost_grasp", "carry"}:
                stage = _slide(env, goal)
        if stage not in {"picked", "released", "slid", "joint_executed"}:
            env.wait(.6)
            return f"{goal.body}:{stage}"
    return stage


def _task(env):
    from evaluation.droid_catalog import TASKS

    return TASKS[env.episode]
