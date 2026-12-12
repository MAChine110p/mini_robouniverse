"""预览从 DROID 100 演示复建的 MuJoCo 场景。"""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import time
import xml.etree.ElementTree as ET

import mujoco
from robosuite.models.base import MujocoXML
from robosuite.models.grippers.robotiq_85_gripper import Robotiq85Gripper
from robosuite.models.robots.manipulators.panda_robot import Panda

from .droid_layout import build_layout
from .droid_video_layouts import LAYOUTS


SCENE_DIR = Path(__file__).resolve().parents[1] / "model" / "droid"
CAMERAS = ("overview", "exterior_image_1_left", "exterior_image_2_left", "wrist_image_left")
# 各段首帧的 Panda 关节构型（弧度），由记录的末端位姿求逆运动学得到。
ARM_START = (0.143299, -0.597100, 0.002958, -2.391270, 0.268760, 1.980949, 0.695783)
SCENES = {
    0: ("marker_in_pot.xml", ARM_START, ("marker", "pot")),
    60: (
        "green_block_in_bowl.xml",
        (0.007035, -0.871275, -0.115113, -2.808135, 0.186469, 1.929082, 0.602117),
        ("green_block", "bowl"),
    ),
    66: (
        "orange_toy_in_wooden_box.xml",
        (-0.036627, -0.320255, -0.084919, -2.526275, 0.144751, 2.151462, 0.866419),
        ("orange_toy", "wooden_box"),
    ),
    74: (
        "yellow_mug_forward.xml",
        (-0.208763, -0.654419, -0.343202, -2.791713, -0.089148, 2.254013, 0.239340),
        ("yellow_mug",),
    ),
    77: (
        "close_drawer.xml",
        (-0.073029, -0.491699, 0.022375, -2.235428, -0.191763, 1.767083, 0.782569),
        ("drawer",),
    ),
    91: (
        "yellow_cube_in_blue_cup.xml",
        (-0.103381, -0.455502, -0.097237, -2.574108, -0.119665, 2.160634, 0.621866),
        ("yellow_cube", "blue_cup", "green_cube"),
    ),
}
SCENE_PATH = SCENE_DIR / SCENES[0][0]
EPISODES = sorted(SCENES.keys() | LAYOUTS.keys())


def load_scene(episode=0, *, task_control=False):
    """加载指定演示对应的场景，返回场景首帧的初始状态。"""
    if episode in SCENES:
        filename, arm_start, _ = SCENES[episode]
        scene = MujocoXML(str(SCENE_DIR / filename))
    else:
        style, _, reverse_views, objects = LAYOUTS[episode]
        arm_start = json.loads((SCENE_DIR / "video_start.json").read_text())[str(episode)]
        # Robosuite 的 MJCF 合并器从文件接受场景，生成的布局不依赖外部资产。
        with NamedTemporaryFile(mode="w", suffix=".xml", encoding="utf-8") as source:
            source.write(build_layout(episode, style, objects, reverse_views))
            source.flush()
            scene = MujocoXML(source.name)
    arm = Panda()
    motors = list(arm.actuator)
    gripper = Robotiq85Gripper()
    arm.add_gripper(gripper)

    # 任务模式提高位置跟踪增益，沿用模型提供的关节与执行器限位。
    for motor, joint_name, kp, kv in zip(
        motors, arm.joints, (320, 320, 240, 240, 90, 70, 55), (30, 30, 25, 25, 10, 8, 6),
        strict=True,
    ):
        joint = arm.worldbody.find(f".//joint[@name='{joint_name}']")
        torque_range = motor.attrib.pop("ctrlrange")
        if task_control:
            kp *= 8 if episode in SCENES else 3
            kv *= 1.8
        motor.tag = "position"
        motor.attrib.update(kp=str(kp), kv=str(kv), ctrlrange=joint.get("range"), forcerange=torque_range)

    for body in arm.worldbody.iter("body"):
        body.set("gravcomp", "1")
    for site in arm.worldbody.iter("site"):
        site.set("rgba", "0 0 0 0")
    for geom in arm.worldbody.iter("geom"):
        if geom.get("group") == "0":
            geom.set("rgba", "0 0 0 0")

    hand = arm.worldbody.find(f".//body[@name='{arm.eef_name['right']}']")
    # 腕部机位固定在法兰上，随机械臂运动。
    ET.SubElement(
        hand, "camera", name="wrist_image_left", mode="fixed",
        pos="-0.075 -0.070 0.057",
        xyaxes="0.1909 -0.9804 -0.0486 -0.8559 -0.1905 0.4808", fovy="57.95",
    )

    scene.merge(arm)
    if task_control:
        # The preview asset uses soft tendons and can fold its passive joints
        # inside out. Constrain the Robotiq parallelogram for repeatable grasps.
        equality = scene.root.find("equality")
        contact = scene.root.find("contact")
        for side, driver in (("left", "finger_joint"), ("right", "right_outer_knuckle_joint")):
            for link, ratio in (("inner_finger", -1), ("inner_knuckle", 1)):
                ET.SubElement(equality, "joint",
                              joint1=f"gripper0_{side}_{link}_joint",
                              joint2=f"gripper0_{driver}",
                              polycoef=f"0 {ratio} 0 0 0", solref="0.004 1")
            for link in ("inner_finger", "outer_knuckle"):
                ET.SubElement(contact, "exclude", body1=f"gripper0_{side}_{link}",
                              body2=f"gripper0_{side}_inner_knuckle")
        for tendon in scene.root.findall("tendon/fixed"):
            if tendon.get("name", "").startswith("gripper0_"):
                tendon.attrib.update(stiffness="0", limited="false")
        for joint in scene.worldbody.iter("joint"):
            if joint.get("name", "").startswith("gripper0_"):
                joint.set("damping", "0.12")
                joint.set("armature", "0.002")
        for motor in scene.root.findall("actuator/position"):
            if motor.get("name", "").startswith("gripper0_"):
                motor.set("kp", "28")
                motor.set("kv", "1.5")
        for geom in scene.worldbody.iter("geom"):
            if geom.get("name", "").startswith("gripper0_") and "fingertip_collision" in geom.get("name"):
                geom.set("friction", "1.7 0.008 0.001")
                geom.set("condim", "4")
                geom.set("priority", "1")
            if geom.get("name", "").endswith("fingerpad_collision"):
                geom.set("friction", "1.7 0.008 0.001")
                geom.set("condim", "4")
                geom.set("priority", "1")
    keyframes = ET.SubElement(scene.root, "keyframe")
    ET.SubElement(keyframes, "key", name="video_start")
    model = scene.get_model()
    data = mujoco.MjData(model)
    start = model.key("video_start")
    for name, angle in zip(arm.joints, arm_start, strict=True):
        start.qpos[model.joint(name).qposadr[0]] = angle
    for motor, angle in zip(motors, arm_start, strict=True):
        start.ctrl[model.actuator(motor.get("name")).id] = angle
    mujoco.mj_resetDataKeyframe(model, data, start.id)
    mujoco.mj_forward(model, data)
    return model, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=int, default=0, metavar="ID", help="DROID 100 演示编号")
    parser.add_argument("--list", action="store_true", help="列出可预览的演示与布局说明")
    parser.add_argument("--view", choices=CAMERAS, default="overview", help="窗口初始机位")
    parser.add_argument("--headless", action="store_true", help="无窗口运行一秒物理仿真")
    parser.add_argument("--snapshot-dir", type=Path, help="保存四个机位的初始画面")
    args = parser.parse_args()
    if args.list:
        for episode in EPISODES:
            description = SCENES[episode][0] if episode in SCENES else LAYOUTS[episode][1]
            print(f"{episode:02d}  {description}")
        return
    if args.episode not in EPISODES:
        parser.error(f"找不到 episode {args.episode}，使用 --list 查看演示编号")
    model, data = load_scene(args.episode)

    if args.snapshot_dir:
        from PIL import Image

        args.snapshot_dir.mkdir(parents=True, exist_ok=True)
        with mujoco.Renderer(model, height=540, width=960) as renderer:
            for camera in CAMERAS:
                renderer.update_scene(data, camera=camera)
                Image.fromarray(renderer.render()).save(args.snapshot_dir / f"{camera}.png")

    if args.headless:
        mujoco.mj_step(model, data, nstep=round(1 / model.opt.timestep))
        mujoco.mj_forward(model, data)
        print(f"仿真时间 {data.time:.2f} 秒")
        tracked = (SCENES[args.episode][2] if args.episode in SCENES else
                   [spec[1] for spec in LAYOUTS[args.episode][3]])
        for name in tracked:
            print(f"{name}（米）{data.body(name).xpos.round(4).tolist()}")
        return

    from mujoco import viewer

    substeps = round(1 / (60 * model.opt.timestep))
    with viewer.launch_passive(model, data, show_left_ui=False, show_right_ui=False) as window:
        with window.lock():
            window.cam.type = mujoco.mjtCamera.mjCAMERA_FIXED
            window.cam.fixedcamid = model.camera(args.view).id
        while window.is_running():
            deadline = time.monotonic() + substeps * model.opt.timestep
            with window.lock():
                mujoco.mj_step(model, data, nstep=substeps)
            window.sync()
            time.sleep(max(0, deadline - time.monotonic()))


if __name__ == "__main__":
    main()
