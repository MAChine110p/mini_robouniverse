"""Physical waypoint oracles for the hand-built DROID scenes."""

import numpy as np


def _orientation(env, closing, approach=(0., 0., -1.)):
    approach = np.asarray(approach, dtype=float)
    approach /= np.linalg.norm(approach)
    closing = np.asarray(closing, dtype=float)
    closing = closing - (approach @ closing) * approach
    closing /= np.linalg.norm(closing)
    current = env._data.site("gripper0_grip_site").xmat.reshape(3, 3)[:, 0]
    if current @ closing < 0:
        closing = -closing
    return np.column_stack((closing, np.cross(approach, closing), approach))


def _grasp_and_lift(env, name, point, rotation, clearance):
    env.grip(False)
    above = point.copy()
    above[2] = clearance
    if not env.move_pose(above, rotation):
        return "抓取前接近失败"
    if not env.move_pose(point, rotation, tolerance=0.010):
        return "无法到达抓取点"
    env.grip(True)
    if not env.grasped(name):
        return "闭爪后没有双指接触"
    if not env.move_pose(above, rotation) or not env.grasped(name):
        return "抬升时未保持夹持"
    return ""


def _place_in(env):
    subject, receptacle, min_z, drop_z, clearance = {
        0: ("marker", "pot", 0.021, 0.058, 0.18),
        60: ("green_block", "bowl", 0.024, 0.076, 0.19),
        66: ("orange_toy", "wooden_box", -0.004, 0.120, 0.18),
        91: ("yellow_cube", "blue_cup", 0.024, 0.100, 0.20),
    }[env.episode]
    data = env._data
    subject_body = data.body(subject)
    point = subject_body.xpos.copy()
    if env.episode in (0, 66):
        point[2] += 0.013
    point[2] = max(min_z, point[2])
    axes = subject_body.xmat.reshape(3, 3)
    closing = np.cross([0, 0, 1], axes[:, 2]) if env.episode == 0 else axes[:, 1]
    rotation = _orientation(env, closing)
    invalid = _grasp_and_lift(env, subject, point, rotation, clearance)
    if invalid:
        return invalid

    frame = data.body(receptacle)
    destination = frame.xpos.copy()
    if env.episode == 66:
        # The existing box cover obscures the far half of the mouth. The
        # toy's initial orientation fits through the opening at the near half.
        box_rotation = frame.xmat.reshape(3, 3)
        destination += box_rotation @ np.array([-0.056, 0., 0.])
    # Measure the actual object offset after lifting.
    offset = env.fingertip_pos - subject_body.xpos
    above = destination + offset
    above[2] = clearance
    if not env.move_pose(above, rotation):
        return "无法到达容器上方"
    release = destination + offset
    release[2] = destination[2] + drop_z + offset[2]
    if not env.move_pose(release, rotation, tolerance=0.012):
        return "放置前未到达释放点"
    env.grip(False)
    env.move_pose(above, rotation)
    return "释放完成"


def _move_mug(env):
    mug = env._data.body("yellow_mug")
    direction = np.array([-0.95, 0.31, 0.])
    direction /= np.linalg.norm(direction)
    point = mug.xpos + 0.036 * direction + [0., 0., 0.075]
    rotation = _orientation(env, direction)
    env.grip(False)
    above = point.copy()
    above[2] = 0.14
    if not env.move_pose(above, rotation) or not env.move_pose(point, rotation, tolerance=.010):
        return "无法到达杯口抓取点"
    env.grip(True)
    if not env.grasped("yellow_mug"):
        return "闭爪后没有双指接触"
    destination = env.fingertip_pos + 0.20 * direction
    if not env.move_pose(destination, rotation) or not env.grasped("yellow_mug"):
        return "杯子未沿桌面保持夹持至目标点"
    env.grip(False)
    env.move_pose(destination + [0., 0., 0.13], rotation)
    return "已沿桌面移动杯子"


def _close_drawer(env):
    data = env._data
    direction = data.body("drawer").xmat.reshape(3, 3)[:, 0]
    rotation = _orientation(env, np.cross([0, 0, 1], direction), (0.36*direction[0], 0.36*direction[1], -1))
    handle = data.geom("handle_grip").xpos.copy()
    point = handle - 0.085 * direction
    env.grip(True)
    if not env.move_pose(point + [0., 0., 0.20], rotation):
        return "无法到达抽屉外侧"
    if not env.move_pose(point, rotation):
        return "无法降低夹爪到把手高度"
    slide = data.joint("drawer_slide")
    travel = -float(slide.qpos[0])
    env.move_pose(handle + (travel + 0.020)*direction, rotation)
    if slide.qpos[0] < -0.012:
        return "推动后抽屉仍未到位"
    env.move_pose(env.fingertip_pos - 0.075*direction, rotation)
    return "抽屉已推至限位"


def run_oracle(env):
    """Actuate only the robot and return the final execution stage."""
    if env.episode == 77:
        stage = _close_drawer(env)
    elif env.episode == 74:
        stage = _move_mug(env)
    else:
        stage = _place_in(env)
    env.wait(1.0)
    return stage
