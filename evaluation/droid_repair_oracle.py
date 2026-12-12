"""Reference motions for tasks whose success includes an observable interaction."""

import numpy as np
from scipy.spatial.transform import Rotation

from .droid_catalog import inside
from .droid_oracle import UP, _frame, _move, _pick, _transfer


def place_after_contact(env, goal):
    result, rotation = _pick(env, goal)
    if rotation is None:
        return result
    data = env._data
    short = data.body("short_orange_piece")
    long = data.body("long_orange_piece")
    offset = env.fingertip_pos - short.xpos
    target = long.xpos + np.array([-.030, .043, .005]) + offset
    _move(env, target + UP * .10, rotation)
    _move(env, target, rotation, tolerance=.018)
    _move(env, target + np.array([0, -.031, 0]), rotation, tolerance=.017)
    env.grip(False)
    _move(env, target + UP * .10, rotation)
    env.wait(.6)
    return "released"


def wipe_board(env, goal):
    result, rotation = _pick(env, goal)
    if rotation is None:
        return result
    data = env._data
    eraser = data.body("duster")
    board = data.body("whiteboard").xpos.copy()
    offset = env.fingertip_pos - eraser.xpos
    start = board + np.array([-.077, 0, .009]) + offset
    _move(env, start + UP * .09, rotation)
    _move(env, start, rotation, tolerance=.015)
    for dx in (.035, .070, .105, .15):
        _move(env, start + np.array([dx, 0, -.002]), rotation, tolerance=.018)
    _move(env, start + np.array([.15, 0, .065]), rotation)
    _move(env, np.array([.46, .10, .016]) + offset, rotation)
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .085, rotation)
    env.wait(.8)
    return "released"


def press_fixture(env, geom, direction, travel, *, stop=None):
    data = env._data
    center = data.geom(geom).xpos.copy()
    direction = np.asarray(direction)
    if abs(direction[2]) < .5:
        jaw = _frame(np.cross(UP, direction), [0, 0, -1])
    else:
        jaw = _frame([1., 0, 0])
    env.grip(True)
    start = center - direction * .042
    if not _move(env, start + UP * .080, jaw, tolerance=.020):
        return "fixture_approach"
    if not _move(env, start, jaw, tolerance=.020):
        return "fixture_precontact"
    for displacement in np.linspace(.016, .042 + travel, 7):
        env.move_pose(start + direction * displacement, jaw, tolerance=.012, max_steps=35)
        if stop is not None and stop():
            break
    if stop is not None:
        env.move_pose(start, jaw, tolerance=.015)
    env.move_pose(start + UP * .075, jaw)
    env.grip(False)
    env.wait(.5)
    return "joint_executed"


def align_spout(env):
    data = env._data
    joint_name = "faucet_joint"
    anchor = data.joint(joint_name).xanchor.copy()
    tip = data.geom("faucet_nozzle_tip").xpos.copy()
    axis = data.joint(joint_name).xaxis.copy()
    radial = tip - anchor
    direction = np.cross(axis, radial)
    direction /= np.linalg.norm(direction)
    jaw = _frame(np.cross(UP, direction), [.34, 0, -1.])
    if env.rotation[:, 0] @ jaw[:, 0] < 0:
        jaw[:, :2] *= -1
    env.grip(True)
    contact = tip + np.array([-.008, 0, .015])
    start = contact - direction * .032
    if not _move(env, start + UP * .10, jaw) or not _move(env, start, jaw):
        return "spout_approach"
    angle = float(data.joint(joint_name).qpos[0])
    for delta in np.linspace(0, -angle + .13, 14):
        turn = Rotation.from_rotvec(axis * delta).as_matrix()
        target = anchor + turn @ (contact - anchor)
        env.move_pose(target - direction * .012, jaw, tolerance=.015, max_steps=45)
        if abs(data.joint(joint_name).qpos[0]) < .066:
            break
    env.move_pose(env.fingertip_pos + UP * .10, jaw)
    env.grip(False)
    return "joint_executed"


def tap(env):
    if env.episode == 81:
        turn = align_spout(env)
        if turn != "joint_executed":
            return turn
        return press_fixture(env, "faucet_open_side", (0, 0, -1), .044)
    press_fixture(env, "faucet_open_side", (0, 0, -1), .027)
    press_fixture(env, "faucet_close_side", (0, 0, -1), .029)
    return _transfer(env, inside("spoon", "dish_rack"))


def cycle_carton(env):
    center = env._data.geom("carton_lid_tab").xpos.copy()
    anchor = env._data.joint("carton_lid_joint").xanchor.copy()
    axis = env._data.joint("carton_lid_joint").xaxis.copy()
    jaw = _frame(axis)
    env.grip(False)
    if not _move(env, center + UP * .075, jaw) or not _move(env, center, jaw):
        return "lid_approach"
    env.grip(True)
    if not env.grasped("carton_lid"):
        return "lid_grasp"
    radial = env.fingertip_pos - anchor
    angles = np.r_[np.linspace(0, .90, 12)[1:], np.linspace(.90, .04, 12)[1:]]
    for angle in angles:
        turn = Rotation.from_rotvec(axis * angle).as_matrix()
        if not _move(env, anchor + turn @ radial, turn @ jaw, tolerance=.022):
            break
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .085, env.rotation)
    env.wait(.8)
    return "joint_executed"


def pull_drawer(env):
    data = env._data
    center = data.geom("organizer_drawer_handle").xpos.copy()
    jaw = _frame([0., 1., 0.])
    env.grip(False)
    if not _move(env, center + np.array([-.027, 0, .075]), jaw):
        return "drawer_approach"
    if not _move(env, center, jaw):
        return "drawer_handle"
    env.grip(True)
    if not env.grasped("transparent_organizer_drawer"):
        return "drawer_grasp"
    for travel in (.025, .050, .075, .10):
        target = center - np.array([travel, 0, -.006])
        env.move_pose(target, jaw, tolerance=.019, max_steps=70)
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .08, jaw)
    env.wait(.65)
    return "joint_executed"


def run_fixture_reference(env, task):
    episode = env.episode
    if episode == 7:
        return place_after_contact(env, task.goals[0])
    if episode == 22:
        return wipe_board(env, task.goals[0])
    if episode in {48, 99}:
        return move_grains(env, task.goals[0])
    if episode in {52, 81}:
        return tap(env)
    if episode == 59:
        button = env._data.joint("cream_box_button_joint")
        return press_fixture(env, "cream_box_button_cap", (1, 0, 0), .003,
                             stop=lambda: button.qpos[0] >= .0028)
    if episode == 72:
        return nest_and_carry(env, task)
    if episode == 82:
        return cycle_carton(env)
    if episode == 86:
        return press_fixture(env, "toaster_lever_cap", (0, 0, -1), .035)
    return pull_drawer(env)


def move_grains(env, goal):
    result, rotation = _pick(env, goal)
    if rotation is None:
        return result
    data = env._data
    tool = env._model.body(goal.body)
    head = int(tool.geomadr[0]) + 1
    if env.episode == 99:
        relative = data.geom_xpos[head] - env.fingertip_pos
        turns = [Rotation.from_rotvec(rotation[:, 0] * angle).as_matrix() for angle in (-.48, .48)]
        turn = min(turns, key=lambda candidate: (candidate @ relative)[2])
        wrist = turn @ rotation
        if _move(env, env.fingertip_pos + UP * .035, wrist, tolerance=.018):
            rotation = wrist
    offset = env.fingertip_pos - data.geom_xpos[head]
    x, y, z = (.583, -.008, .015) if env.episode == 48 else (.578, .086, .017)
    start = np.array([x, y, z]) + offset
    _move(env, start + UP * .10, rotation)
    _move(env, start, rotation, tolerance=.018)
    if env.episode == 99:
        for dx in np.arange(.006, .057, .006):
            desired = np.array([x + dx, y, .026])
            if not env.grasped(goal.body):
                break
            correction = desired - data.geom_xpos[head]
            _move(env, env.fingertip_pos + correction, rotation, tolerance=.014)
            if "grains_moved_with_tool" in env._events.seen:
                break
    else:
        for dx, dy in ((.030, 0), (.057, 0), (.048, .026), (.005, .026)):
            _move(env, start + np.array([dx, dy, 0]), rotation, tolerance=.018)
    _move(env, env.fingertip_pos + UP * .10, rotation)
    target = np.array([.50, -.12, .024]) + offset
    _move(env, target + UP * .07, rotation)
    _move(env, target, rotation)
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .09, rotation)
    env.wait(.75)
    return "released"


def handle_cloth(env, goal):
    """Pinch an edge, lift it, then drape or lower the sheet onto its support."""
    data = env._data
    grid = np.array([data.body(f"{goal.body}_{i}").xpos for i in range(35)]).reshape(7, 5, 3)
    front = grid[0]
    along_edge = front[-1] - front[0]
    jaw = _frame(np.cross(UP, along_edge))
    if env.rotation[:, 0] @ jaw[:, 0] < 0:
        jaw[:, :2] *= -1
    for point in (front[2], front[1], front[3]):
        pickup = point + UP * .023
        env.grip(False)
        if not _move(env, pickup + UP * .09, jaw, tolerance=.019):
            continue
        env.grip(False, position=.38)
        if not _move(env, pickup, jaw, tolerance=.012):
            continue
        env.grip(True)
        _move(env, pickup + UP * .135, jaw, tolerance=.020)
        if data.flexvert_xpos[:, 2].max() > point[2] + .055:
            break
    else:
        env.grip(False)
        return "cloth_grasp"
    receiver = data.body(goal.target).xpos.copy()
    if goal.kind == "cloth_inside":
        from .droid_verifier import _cavity

        _, _, rim, _ = _cavity(env.episode, goal.target)
        place = receiver + np.array([0, 0, rim + .045])
    else:
        place = receiver + np.array([-.018, 0, .065])
    _move(env, place + UP * .14, jaw, tolerance=.025)
    _move(env, place, jaw, tolerance=.018)
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .10, jaw)
    env.wait(1.6)
    return "released"


def nest_and_carry(env, task):
    stage = _transfer(env, task.goals[0])
    if stage != "released":
        return stage
    body = env._data.body("red_bowl")
    goal = task.goals[1]
    receiver = env._data.body(goal.target)
    for approach in ([.66, 0, -.75], [.50, 0, -.87], [.88, 0, -.47]):
        jaw = _frame(UP, approach)
        env.grip(False)
        contact = body.xpos + np.array([-.059, 0, .044])
        start = contact + np.array([-.061, 0, .065])
        if not _move(env, start, jaw, tolerance=.017):
            continue
        env.grip(False, position=.34)
        if not _move(env, contact, jaw, tolerance=.018):
            continue
        env.grip(True)
        env.move_pose(contact + UP * .10, jaw, tolerance=.018)
        if env.grasped("red_bowl"):
            break
    else:
        env.grip(False)
        return "nested_bowl_grasp"
    target = receiver.xpos + receiver.xmat.reshape(3, 3) @ goal.offset
    offset = env.fingertip_pos - body.xpos
    place = target + offset + UP * .012
    raised = place + UP * .045
    intermediate = np.array([raised[0], env.fingertip_pos[1], raised[2]])
    for position in (intermediate, raised, place):
        if not _move(env, position, jaw, tolerance=.021) or not env.grasped("red_bowl"):
            env.grip(False)
            env.move_pose(env.fingertip_pos + UP * .06, jaw)
            env.wait(.6)
            return "nested_bowl_carry"
    env.grip(False)
    env.move_pose(env.fingertip_pos + UP * .085, jaw)
    env.wait(1.0)
    return "released"
