"""Private, read-only ground-truth verifier for procedural DROID tasks."""

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from evaluation.droid_catalog import TASKS
from simulation.droid_video_layouts import LAYOUTS


_GEOM = mujoco.mjtGeom
_AXIS_DIRECTIONS = np.array([
    (x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)
    if (x, y, z) != (0, 0, 0)
])
_AXIS_DIRECTIONS = _AXIS_DIRECTIONS / np.linalg.norm(_AXIS_DIRECTIONS, axis=1)[:, None]


def _active_contacts(model, data, body, *, upward=False):
    """Yield the bodies supporting/touching the source and their contact geom IDs."""
    for index in range(data.ncon):
        contact = data.contact[index]
        first, second = contact.geom
        if first < 0 or second < 0 or contact.dist > .0015:
            continue
        first_body, second_body = model.geom_bodyid[[first, second]]
        if first_body == body and second_body != body and (not upward or contact.frame[2] < -.25):
            yield second_body, second
        elif second_body == body and first_body != body and (not upward or contact.frame[2] > .25):
            yield first_body, first


def _finger_contacts(model, data, body):
    sides = set()
    for _, geom in _active_contacts(model, data, body):
        name = model.geom(geom).name
        for side in ("left", "right"):
            if name in {
                f"gripper0_{side}_fingerpad_collision",
                f"gripper0_{side}_fingertip_collision",
                f"gripper0_{side}_inner_finger_collision",
            }:
                sides.add(side)
    return sides


def _is_settled(data, body):
    angular, linear = data.cvel[body].reshape(2, 3)
    return np.linalg.norm(linear) < .035 and np.linalg.norm(angular) < 1.6


def _collision_points(model, data, body):
    """Sample the source collision solids in world coordinates."""
    start = model.body_geomadr[body]
    for geom in range(start, start + model.body_geomnum[body]):
        if not (model.geom_contype[geom] or model.geom_conaffinity[geom]):
            continue
        size = model.geom_size[geom]
        kind = model.geom_type[geom]
        if kind == _GEOM.mjGEOM_BOX:
            corners = _AXIS_DIRECTIONS[np.all(_AXIS_DIRECTIONS != 0, axis=1)]
            points = np.sign(corners) * size
        elif kind in (_GEOM.mjGEOM_ELLIPSOID, _GEOM.mjGEOM_SPHERE):
            radii = size if kind == _GEOM.mjGEOM_ELLIPSOID else np.full(3, size[0])
            points = _AXIS_DIRECTIONS * radii
        elif kind in (_GEOM.mjGEOM_CAPSULE, _GEOM.mjGEOM_CYLINDER):
            radius, half_height = size[:2]
            if kind == _GEOM.mjGEOM_CAPSULE:
                sphere = _AXIS_DIRECTIONS * radius
                points = np.concatenate((sphere + (0, 0, half_height), sphere - (0, 0, half_height)))
                points = np.concatenate((points, [[0, 0, -half_height], [0, 0, half_height]]))
            else:
                theta = np.arange(16) * np.pi / 8
                ring = np.column_stack((radius * np.cos(theta), radius * np.sin(theta),
                                       np.full(16, half_height)))
                points = np.concatenate((ring, ring * (1, 1, -1)))
        else:
            points = np.zeros((1, 3))
        rotation = data.geom_xmat[geom].reshape(3, 3)
        yield from data.geom_xpos[geom] + points @ rotation.T


def _cavity(episode, target):
    """Return local halfwidths, rim height and wall slope."""
    if target == "sink":
        style = LAYOUTS[episode][0]
        return (.157, .227 if style == "sink_double" else .142, .136, 0)
    spec = next(spec for spec in LAYOUTS[episode][3] if spec[1] == target)
    kind, (a, b, height) = spec[0], spec[6]
    if kind in {"cup", "mug", "bowl", "pot"}:
        return (a - .002, 0, height, .30 if kind == "bowl" else 0)
    if kind in {"microwave", "microwave_open"}:
        return (a - .012, b - .012, height - .012, 0)
    wall = .013 if kind == "toaster" else .005
    return (a - wall, b - wall, height, 0)


def _supported_by(model, data, source, target, *, through=()):
    """Follow upward support to the target through explicitly allowed props."""
    queue = [source]
    visited = {source}
    while queue:
        body = queue.pop()
        for contact_body, _ in _active_contacts(model, data, body, upward=True):
            if contact_body == target:
                return True
            if contact_body in through and contact_body not in visited:
                visited.add(contact_body)
                queue.append(contact_body)
    return False


def _inside_toaster_slot(model, data, goal, source, target, points, half_x, half_y, rim):
    divider = model.geom(f"{goal.target}_divider").size[0]
    bottom = model.geom(f"{goal.target}_bottom")
    # Reflect the selected compartment so its inner boundary is at +divider.
    slot_x = np.sign(goal.offset[0]) * points[:, 0]
    depth = points[:, 2].min()
    floor = bottom.pos[2] + bottom.size[2]
    if not floor - .002 <= depth <= rim - .020:
        return False
    if (slot_x.min() < divider - .002 or slot_x.max() > half_x + .002
            or np.any(np.abs(points[:, 1]) > half_y + .002)):
        return False
    return any(body == target and geom == bottom.id
               for body, geom in _active_contacts(model, data, source, upward=True))


def _inside_goal(env, goal, source, target, center, frame):
    model, data = env._model, env._data
    half_x, half_y, rim, slope = _cavity(env.episode, goal.target)
    if center[2] < -.008 or center[2] > rim + .006 or frame[2, 2] < .75:
        return False
    if half_y and max(abs(center[0]) - half_x, abs(center[1]) - half_y) > .005:
        return False
    if not half_y and np.linalg.norm(center[:2]) > half_x + .005:
        return False
    # A long pen or utensil may protrude vertically. Its collision geometry
    # beneath the rim must remain within the vessel, and rest against it.
    points = (np.array(list(_collision_points(model, data, source))) - data.xpos[target]) @ frame
    submerged = points[points[:, 2] < rim - .004]
    if not submerged.size:
        return False
    if goal.target == "toaster":
        return _inside_toaster_slot(model, data, goal, source, target, submerged, half_x, half_y, rim)
    if half_y:
        fits = np.all(np.abs(submerged[:, :2]) <= (half_x + .008, half_y + .008))
    else:
        radius = half_x - slope * (rim - np.maximum(0, submerged[:, 2]))
        fits = np.all(np.linalg.norm(submerged[:, :2], axis=1) <= radius + .008)
    resting = any(body == target for body, _ in _active_contacts(model, data, source))
    if not resting:
        peers = {model.body(other.body).id for other in TASKS[env.episode].goals
                 if other.kind == "inside" and other.target == goal.target and other.body != goal.body}
        resting = _supported_by(model, data, source, target, through=peers)
    if not fits or not resting:
        return False
    offset = np.asarray(goal.offset[:2])
    if not np.any(offset):
        return True
    # A placement anywhere in the requested compartment is valid.
    return np.linalg.norm(center[:2] - offset) <= (goal.threshold or max(.045, .52 * np.linalg.norm(offset)))



def _cloth_failure(env, goal):
    model, data = env._model, env._data
    flex = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_FLEX, goal.body)
    start, count = model.flex_vertadr[flex], model.flex_vertnum[flex]
    vertices = data.flexvert_xpos[start:start + count]
    nodes = model.flex_vertbodyid[start:start + count]
    speed = np.max(np.linalg.norm(data.cvel[nodes, 3:], axis=1))
    target = data.body(goal.target)
    frame = target.xmat.reshape(3, 3)
    local = (vertices - target.xpos) @ frame
    contact = data.contact
    supported = False
    for part in (0, 1):
        active = (contact.flex[:, part] == flex) & (contact.geom[:, 1 - part] >= 0)
        active &= (contact.efc_address >= 0) & (contact.dist <= .0015)
        ids = model.geom_bodyid[contact.geom[active, 1 - part]]
        if goal.kind == "cloth_inside":
            supported |= bool(np.any(ids == target.id))
        else:
            supports = {target.id, model.body("right_white_cloth").id}
            supported |= bool(supports.intersection(ids))
        if any("gripper0_" in model.body(body).name for body in np.unique(ids)):
            return f"{goal.body} 仍与夹爪接触"
    if not supported or speed > .08:
        return f"{goal.body} 未在 {goal.target} 接触落稳"
    if goal.kind == "cloth_inside":
        x, y, rim, _ = _cavity(env.episode, goal.target)
        if (np.max(np.abs(local[:, 0])) <= x + .004
                and np.max(np.abs(local[:, 1])) <= y + .004
                and np.min(local[:, 2]) >= .002 and np.max(local[:, 2]) <= rim + .010):
            return ""
        return f"{goal.body} 仍有布面超出 {goal.target} 的内腔"
    centers = local.reshape(7, 5, 3).mean(axis=1)
    fold_gap = np.linalg.norm(centers[0] - centers[-1])
    fold_depth = np.max(np.linalg.norm(centers - centers[0], axis=1))
    if (fold_gap <= .065 and fold_depth >= .050 and np.max(np.abs(local[:, 0])) <= .12
            and np.max(np.abs(local[:, 1])) <= .095):
        return ""
    return f"{goal.body} 折边距离 {fold_gap:.3f} 米或未叠在目标衣堆上"

def _goal_failure(env, goal):
    if goal.kind in {"cloth_inside", "cloth_fold"}:
        return _cloth_failure(env, goal)
    model, data = env._model, env._data
    if goal.kind == "joint":
        joint = model.joint(goal.body)
        value = float(data.qpos[joint.qposadr[0]])
        expected = goal.offset[0]
        if abs(value - expected) <= goal.threshold:
            return ""
        return f"{goal.body} 位移或角度为 {value:.3f}，目标 {expected:.3f} ± {goal.threshold:.3f}"

    source = model.body(goal.body).id
    current = data.xpos[source]
    initial = env.initial_positions[goal.body]
    fingers = _finger_contacts(model, data, source)
    if goal.kind in {"grasp", "carry"}:
        rise = float(current[2] - initial[2])
        carried = goal.kind == "grasp" or current[0] - initial[0] <= .75 * goal.offset[0]
        if len(fingers) == 2 and rise >= (goal.threshold or .045) and carried:
            return ""
        return f"{goal.body} 抬升 {rise:.3f} 米，X 位移 {current[0] - initial[0]:.3f} 米，接触夹指 {len(fingers)} 侧"

    if fingers:
        return f"{goal.body} 仍与夹指接触"
    if not _is_settled(data, source):
        return f"{goal.body} 尚未静置"
    supports = {body for body, _ in _active_contacts(model, data, source, upward=True)}
    if goal.kind == "released":
        return "" if supports and current[2] >= -.02 else f"{goal.body} 已松开但未获得支撑"
    if goal.kind == "turn":
        joint = int(model.body(source).jntadr[0])
        address = int(model.jnt_qposadr[joint])
        quat = env.initial_qpos[address + 3:address + 7]
        initial_frame = Rotation.from_quat(quat, scalar_first=True).as_matrix()
        forward = data.xmat[source].reshape(3, 3)[:, 0]
        yaw = float(np.arctan2(np.cross(initial_frame[:, 0], forward)[2], initial_frame[:, 0] @ forward))
        support_id = model.body(goal.target).id if goal.target else 0
        if (support_id in supports and abs(yaw) >= goal.threshold
                and data.xmat[source, 8] > .92 and np.linalg.norm(current[:2] - initial[:2]) < .13):
            return ""
        return f"{goal.body} 转动 {yaw:.3f} 弧度或失去原支撑"
    if goal.kind == "table":
        distance = np.linalg.norm(current[:2] - goal.offset[:2])
        if 0 in supports and current[2] >= -.02 and distance <= (goal.threshold or .045):
            return ""
        return f"{goal.body} 距桌面目标 {distance:.3f} 米，桌面支撑={0 in supports}"
    if goal.kind == "move":
        shift = current[:2] - initial[:2]
        travel = np.linalg.norm(goal.offset[:2])
        direction = np.asarray(goal.offset[:2]) / travel
        progress = float(shift @ direction)
        lateral = np.linalg.norm(shift - progress * direction)
        if progress >= (goal.threshold or .7 * travel) and lateral <= .075 and supports and current[2] >= -.02:
            return ""
        return f"{goal.body} 沿目标方向移动 {progress:.3f} 米，横向偏差 {lateral:.3f} 米"

    target = model.body(goal.target).id
    frame = data.xmat[target].reshape(3, 3)
    local = (current - data.xpos[target]) @ frame
    distance = np.linalg.norm(local[:2] - goal.offset[:2])
    if goal.kind == "near":
        target_initial = env.initial_positions[goal.target]
        gain = np.linalg.norm(initial[:2] - target_initial[:2]) - np.linalg.norm(local[:2])
        if distance <= (goal.threshold or .045) and gain > .025 and supports and current[2] >= -.02:
            return ""
        return f"{goal.body} 距 {goal.target} 附近的目标位置 {distance:.3f} 米，靠近量 {gain:.3f} 米"
    if goal.kind == "inside":
        if _inside_goal(env, goal, source, target, local, frame):
            return ""
        return f"{goal.body} 未落稳在 {goal.target} 的目标内腔，局部位置 {local.round(3).tolist()}"
    if goal.kind == "on":
        if goal.target == "pantry":
            layout = next(prop for prop in LAYOUTS[env.episode][3] if prop[1] == goal.target)
            depth, width, _ = layout[6]
            points = (np.array(list(_collision_points(model, data, source))) - data.xpos[target]) @ frame
            if (np.min(points[:, 0]) < -depth or np.max(points[:, 0]) > depth - .024
                    or np.max(np.abs(points[:, 1])) > width - .024):
                return f"{goal.body} 的碰撞轮廓超出橱柜层板内侧"
        if goal.upright and data.xmat[source, 8] < .95:
            return f"{goal.body} 尚未直立"
        expected_top = goal.offset[2]
        on_correct_level = not expected_top or abs(local[2] - expected_top) <= .045
        intervening = (model.body("tissue").id,) if goal.target == "tissue_box" else ()
        physically_supported = target in supports or _supported_by(
            model, data, source, target, through=intervening)
        if physically_supported and distance <= (goal.threshold or .05) and on_correct_level:
            return ""
        return f"{goal.body} 未在 {goal.target} 的指定位置获得向上支撑，横向偏差 {distance:.3f} 米"
    raise ValueError(f"未知 DROID 目标类型 {goal.kind}")


def verify(env):
    """Return (success, reason) from live physics, independent of the oracle."""
    task = TASKS[env.episode]
    if task.blockers:
        return False, "。".join(task.blockers)
    failures = [f"未完成动作里程碑 {event}" for event in task.milestones
                if env._events is None or event not in env._events.seen]
    failures.extend(reason for goal in task.goals if (reason := _goal_failure(env, goal)))
    return not failures, "；".join(failures)
