"""为 DROID 视频布局生成可接触的简化 MJCF。"""

import math
import xml.etree.ElementTree as ET


COLORS = {
    "white": "0.91 0.91 0.87 1", "black": "0.10 0.11 0.12 1",
    "gray": "0.43 0.45 0.46 1", "steel": "0.65 0.68 0.70 1",
    "wood": "0.67 0.44 0.24 1", "cardboard": "0.65 0.49 0.30 1",
    "orange": "0.93 0.29 0.05 1", "yellow": "0.94 0.78 0.12 1",
    "red": "0.79 0.12 0.10 1", "blue": "0.11 0.35 0.71 1",
    "cyan": "0.15 0.64 0.68 1", "green": "0.22 0.64 0.30 1",
    "purple": "0.45 0.23 0.56 1", "glass": "0.77 0.90 0.96 0.40",
    "pink": "0.86 0.44 0.64 1",
}


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {
        name: " ".join(map(str, value)) if isinstance(value, tuple) else str(value)
        for name, value in attrs.items()
    })


def geom(parent, kind, color, size, pos=(0, 0, 0), **attrs):
    return element(parent, "geom", type=kind, rgba=COLORS[color], size=size, pos=pos, **attrs)


def box(parent, color, size, pos=(0, 0, 0), **attrs):
    return geom(parent, "box", color, size, pos, **attrs)


def rect_container(body, color, x, y, h, wall=0.005):
    # Keep thin bases from swallowing objects dropped from above the rim.
    bottom = box(body, color, (x, y, wall / 2), name=body.get("name") + "_bottom", mass=0.14)
    bottom.attrib.update(priority="1", solref="0.005 1", solimp="0.97 0.99 0.001")
    for sign in (-1, 1):
        box(body, color, (wall / 2, y, h / 2), (sign * (x - wall / 2), 0, h / 2), mass=0.035)
        box(body, color, (x - wall, wall / 2, h / 2), (0, sign * (y - wall / 2), h / 2), mass=0.035)


def round_container(body, color, radius, height, shape):
    slope = 0.30 if shape == "bowl" else 0.0
    base = radius - height * slope
    wall = 0.003
    sides = 24
    bottom = geom(body, "cylinder", color, (base, wall), name=body.get("name") + "_bottom", mass=0.11)
    bottom.attrib.update(priority="1", solref="0.005 1", solimp="0.97 0.99 0.001")
    for index in range(sides):
        angle = math.tau * index / sides
        middle = (radius + base) / 2
        yaw_sin, yaw_cos = math.sin(angle / 2), math.cos(angle / 2)
        tilt_sin, tilt_cos = math.sin(slope / 2), math.cos(slope / 2)
        box(body, color, (wall, radius * math.tan(math.pi / sides), height / (2 * math.cos(slope))),
            (middle * math.cos(angle), middle * math.sin(angle), height / 2),
            quat=(yaw_cos * tilt_cos, -yaw_sin * tilt_sin, yaw_cos * tilt_sin, yaw_sin * tilt_cos),
            mass=0.005)
    if shape == "mug":
        for z in (height * 0.28, height * 0.78):
            box(body, color, (0.014, 0.005, 0.004), (radius + 0.012, 0, z), mass=0.006)
        box(body, color, (0.004, 0.005, height / 4), (radius + 0.025, 0, height * 0.53), mass=0.012)
    if shape == "pot":
        for sign in (-1, 1):
            box(body, color, (0.012, 0.017, 0.004),
                (sign * (radius + 0.009), 0, height * 0.80), mass=0.012)


def bearing(parent, name, pos, axis, limits, kind="hinge", rest=0):
    body = element(parent, "body", name=name, pos=pos)
    element(body, "joint", name=name + "_joint", type=kind, axis=axis, range=limits,
            damping=0.25, frictionloss=0.08, armature=0.005, ref=rest)
    return body


def faucet(world, x, y, angle, *, valve_style=None):
    box(world, "steel", (0.033, 0.047, 0.007), (x, y, 0.007))
    spout = bearing(world, "faucet", (x, y, 0.018), (0, 0, 1), (-1.35, 1.35), rest=angle)
    spout.set("euler", f"0 0 {angle}")
    geom(spout, "cylinder", "steel", (0.014, 0.078), (0, 0, 0.075), mass=0.09)
    geom(spout, "capsule", "steel", (0.012,), fromto=(0, 0, 0.153, -0.095, 0, 0.153), mass=0.06)
    geom(spout, "capsule", "steel", (0.012,), fromto=(-0.095, 0, 0.153, -0.12, 0, 0.112),
         name="faucet_nozzle_tip", mass=0.04)
    if valve_style is not None:
        # The elevated rocker exposes both sides so the arm can open and
        # close the valve without touching the underside of the worktop.
        valve_x = x - .043
        box(world, "steel", (.022, .022, .047), (valve_x, y - .060, .047))
        lever = bearing(world, "faucet_lever", (valve_x, y - .060, .108),
                        (0, -1, 0), (0, .65))
        lever.find("joint").set("frictionloss", ".14")
        if valve_style == "long":
            opening_size, opening_center = (.029, .012, .006), -.038
        else:
            opening_size, opening_center = (.035, .010, .005), -.026
        box(lever, "steel", opening_size, (opening_center, 0, 0),
            name="faucet_open_side", mass=.029)
        box(lever, "steel", (.025, .010, .005), (.026, 0, 0),
            name="faucet_close_side", mass=.022)
        geom(spout, "cylinder", "cyan", (.005, .115), (-.12, 0, -.012),
             name="faucet_stream", contype=0, conaffinity=0, mass=0, group=1)
    else:
        lever = bearing(world, "faucet_lever", (x, y - 0.040, 0.020),
                        (0, 1, 0), (0, 0.65))
        box(lever, "steel", (.009, .032, .006), (-.008, -.021, .009), mass=.04)



def cabinet_door(body, name, color, x, width, origin, height, opened):
    door = bearing(body, name, (x, width + 0.005, origin),
                   (0, 0, 1), (-1.55, 0.05), rest=opened)
    door.set("euler", f"0 0 {opened}")
    box(door, color, (0.009, width, height / 2), (0, -width, height / 2), mass=0.4)
    box(door, "steel", (0.014, 0.011, height * 0.24),
        (-0.019, -2 * width + 0.029, height / 2), mass=0.04)


def cabinet(world, name, color, x, y, z, width, depth, height, angle, kind):
    body = element(world, "body", name=name, pos=(x, y, z), euler=(0, 0, angle))
    wall = 0.012
    box(body, color, (depth, width, wall), (0, 0, wall))
    box(body, color, (depth, width, wall), (0, 0, height - wall))
    box(body, color, (wall, width, height / 2 - 2 * wall), (depth - wall, 0, height / 2))
    for sign in (-1, 1):
        box(body, color, (depth, wall, height / 2 - 2 * wall),
            (0, sign * (width - wall), height / 2))
    if kind == "shelf":
        for fraction in (0.36, 0.68):
            box(body, color, (depth, width - wall, wall), (0, 0, height * fraction))
    elif kind == "fridge":
        split = height * 0.58
        box(body, color, (depth, width - wall, wall), (0, 0, split))
        cabinet_door(body, name + "_lower_door", color, -depth - 0.010, width, 0, split - 0.002, 0)
        cabinet_door(body, name + "_upper_door", color, -depth - 0.010, width,
                     split + 0.002, height - split - 0.002, 0)
    else:
        cabinet_door(body, name + "_door", color, -depth - 0.010, width * 0.76, 0, height,
                     -1.05 if kind == "microwave_open" else 0)
        # 控制面板与门沿 Y 轴错开。一个按钮保留短行程滑动关节。
        panel_y = -width * 0.88
        box(body, "black", (0.012, width * 0.12, height / 2), (-depth, panel_y, height / 2))
        button = bearing(body, name + "_button", (-depth - 0.014, panel_y, height * 0.27),
                         (1, 0, 0), (0, 0.003), kind="slide")
        box(button, "gray", (0.003, width * 0.07, 0.009), mass=0.005)


def worktop(world, style, episode):
    geom(world, "plane", "gray", (0, 0, 0.05), (0, 0, -0.73))
    box(world, "black", (0.14, 0.31, 0.024), (0.015, 0, -0.027))
    for y in (-0.27, 0.27):
        box(world, "steel", (0.12, 0.014, 0.007), (0.015, y, 0.005))

    if style == "floor":
        return
    if style == "wall":
        box(world, "white", (0.018, 0.62, 0.75), (0.81, 0, 0.014))
        return
    if style in {"round", "round_wood", "round_black"}:
        color = {"round": "white", "round_wood": "wood", "round_black": "black"}[style]
        surface = geom(world, "cylinder", color, (0.47, 0.016), (0.63, 0, -0.016))
        if episode in {31, 48, 99}:
            surface.attrib.update(priority="1", solref="0.006 1", solimp="0.97 0.99 0.001")
        geom(world, "cylinder", "gray", (0.040, 0.35), (0.63, 0, -0.37))
        return
    if style in {"sink", "sink_double", "sink_laundry"}:
        cx, cy = 0.66, 0.12
        hx, hy = (0.165, 0.235) if style == "sink_double" else (0.16, 0.15)
        root = element(world, "body", name="sink", pos=(cx, cy, -0.135))
        rect_container(root, "white" if style == "sink_laundry" else "steel", hx, hy, 0.136, wall=0.008)
        if style == "sink_double":
            box(root, "steel", (hx, 0.008, 0.060), (0, 0, 0.067))
        for low, high in ((.41 if episode == 80 else .155, cx - hx), (cx + hx, 1.11)):
            box(world, "white", ((high - low) / 2, 0.43, 0.020), ((low + high) / 2, 0, -0.02))
        for low, high in ((-0.43, cy - hy), (cy + hy, 0.43)):
            box(world, "white", (hx, (high - low) / 2, 0.02), (cx, (low + high) / 2, -0.02))
        angle = {81: -0.65, 93: 0.62}.get(episode, 0)
        if episode == 52:
            faucet(world, .735, cy + hy + .025, angle, valve_style="short")
        elif episode == 81:
            faucet(world, .735, cy + hy + .025, angle, valve_style="long")
        else:
            faucet(world, cx + hx + .041, cy + .035, angle)
        return
    color = {
        "wood": "wood", "white": "white", "counter": "gray", "stove": "black",
        "black": "black", "bed": "cyan", "sofa": "cardboard", "glass": "glass",
    }[style]
    surface = box(world, color, (0.46, 0.43, 0.018), (0.63, 0, -0.018))
    if episode in {48, 64, 71, 85, 97, 99}:
        # Light props need a stiff worktop contact before they sink.
        surface.attrib.update(priority="1", solref="0.008 1", solimp="0.97 0.995 0.001")
    for x in (0.22, 1.04):
        for y in (-0.36, 0.36):
            box(world, "black", (0.023, 0.023, 0.34), (x, y, -0.376))
    if style == "stove":
        for x in (0.52, 0.84):
            for y in (-0.20, 0.20):
                geom(world, "cylinder", "gray", (0.103, 0.006), (x, y, -0.006))
                geom(world, "cylinder", "black", (0.068, 0.007), (x, y, -0.007))
        box(world, "steel", (0.033, 0.40, 0.052), (1.055, 0, 0.052))
    elif style in {"bed", "sofa"}:
        box(world, color, (0.035, 0.42, 0.18), (1.08, 0, 0.18))



def task_fixture(body, kind, color, a, b, c):
    name = body.get("name")
    if kind == "wipe_board":
        box(body, color, (a, b, c), (0, 0, c))
        for index in range(6):
            x = -.062 + index * .024
            y = .010 * math.sin(index)
            box(body, "black", (.010, .004, .0006), (x, y, 2 * c),
                name=f"whiteboard_mark_{index}", contype=0, conaffinity=0, mass=0)
    elif kind == "button_box":
        box(body, color, (a, b, c / 2), (0, 0, c / 2))
        box(body, "red", (.005, b * .65, .033), (-a, 0, c * .55))
        button = bearing(body, "cream_box_button", (-a - .014, 0, c * .55),
                         (1, 0, 0), (0, .006), kind="slide")
        button.find("joint").set("stiffness", "25")
        geom(button, "cylinder", "yellow", (.016, .006), euler=(0, math.pi / 2, 0),
             name="cream_box_button_cap", mass=.012)
    elif kind == "lever_toaster":
        rect_container(body, color, a, b, c, wall=.013)
        box(body, color, (.009, b - .013, c / 2), (0, 0, c / 2))
        lever = bearing(body, name + "_lever", (-a - .034, 0, c * .85),
                        (0, 0, 1), (-.038, .001), kind="slide")
        lever.find("joint").attrib.update(stiffness="18", frictionloss=".012")
        box(lever, "black", (.019, .016, .005), name="toaster_lever_cap", mass=.013)
    elif kind == "drawer_tray":
        rect_container(body, color, a, b, c)
        box(body, color, (.012, b, c / 2), (-a, 0, c / 2))
    elif kind == "hinged_carton":
        rect_container(body, color, a, b, c)
        lid = bearing(body, "carton_lid", (a, 0, c + .007), (0, 1, 0), (0, 1.35))
        box(lid, color, (a, b, .004), (-a, 0, 0), mass=.026)
        box(lid, color, (.013, .022, .005), (-2 * a - .013, 0, 0),
            name="carton_lid_tab", mass=.004)
    elif kind == "drawer_organizer":
        # The middle drawer slides under the fixed upper compartment with rail clearance.
        for level in (.018, .066, .151, c):
            box(body, color, (a, b, .005), (0, 0, level))
        for sign in (-1, 1):
            box(body, "white", (a, .005, c / 2), (0, sign * b, c / 2))
        box(body, color, (.005, b, c / 2), (a, 0, c / 2))
        drawer = bearing(body, name + "_drawer", (0, 0, .077), (-1, 0, 0),
                         (-.001, .12), kind="slide")
        drawer.find("joint").attrib.update(frictionloss=".055", damping=".16")
        rect_container(drawer, color, a - .010, b - .012, .048)
        box(drawer, "white", (.019, .019, .009), (-a - .050, 0, .032),
            name="organizer_drawer_handle", mass=.022)
        for side in (-1, 1):
            box(drawer, "white", (.027, .005, .006), (-a - .023, side * .016, .032), mass=.006)


def prop(world, spec):
    kind, name, color, x, y, z, dimensions, angle = spec
    a, b, c = dimensions
    if kind in {"shelf", "microwave", "microwave_open", "fridge"}:
        cabinet(world, name, color, x, y, z, b, a, c, angle, kind)
        return
    orientation = angle if isinstance(angle, tuple) else (0, 0, angle)
    if kind == "flex_cloth":
        fabric = element(world, "flexcomp", name=name, type="grid", dim=2,
                         count=(7, 5, 1), spacing=(a / 3, b / 2, .02),
                         radius=.0032, mass=.120, rgba=COLORS[color],
                         pos=(x, y, z + .004), euler=orientation)
        element(fabric, "edge", equality="true", damping=.014,
                solref="0.017 1", solimp="0.94 0.98 0.001")
        element(fabric, "contact", selfcollide="auto", internal="false", condim=3,
                friction="1.25 0.005 0.001", solref="0.005 1",
                solimp="0.96 0.99 0.001")
        return
    body = element(world, "body", name=name, pos=(x, y, z), euler=orientation)
    if kind in {"wipe_board", "button_box", "lever_toaster", "drawer_tray",
                "hinged_carton", "drawer_organizer"}:
        task_fixture(body, kind, color, a, b, c)
        return
    if kind == "switch":
        box(body, color, (0.008, b, c))
        toggle = bearing(body, name + "_toggle", (-0.024, 0, 0), (0, 1, 0), (-0.43, 0.43))
        box(toggle, "white", (0.012, 0.009, 0.012), (-0.006, 0, 0), mass=0.015)
        return
    if kind == "keyboard":
        box(body, color, (a, b, c / 2), (0, 0, c / 2))
        for ix in range(5):
            for iy in range(12):
                pos = (a * (ix - 2) / 2.7, b * (iy - 5.5) / 6.4, c + 0.004)
                key = bearing(body, name + "_key", pos, (0, 0, 1), (-0.004, 0), kind="slide") if (ix, iy) == (2, 5) else body
                box(key, "gray", (a / 7, b / 16, 0.003), (0, 0, 0) if key is not body else pos, mass=0.004)
        return
    if kind in {"sink_rack", "tray", "bin", "toaster", "monitor", "panel"}:
        if kind == "toaster":
            rect_container(body, color, a, b, c, wall=0.013)
            box(body, color, (0.009, b - 0.013, c / 2), (0, 0, c / 2), name=name + "_divider")
        elif kind in {"panel", "monitor"}:
            box(body, color, (a, b, c), (0, 0, c))
            if kind == "monitor":
                box(body, "black", (0.066, b * 0.50, 0.010), (0, 0, 0.01))
        else:
            rect_container(body, color, a, b, c)
            if kind == "sink_rack":
                box(body, color, (a - 0.006, 0.004, c * 0.28), (0, 0, c * 0.28))
        return

    element(body, "freejoint", name=name + "_free")
    if kind in {"cup", "bowl", "mug", "pot"}:
        # Keep the underside above the supporting surface at reset.
        body.set("pos", f"{x} {y} {z + 0.0035}")
        round_container(body, color, a, c, kind)
    elif kind == "funnel":
        geom(body, "cylinder", color, (b, .018), (0, 0, .018), mass=.012)
        for index in range(16):
            theta = math.tau * index / 16
            start = (b * math.cos(theta), b * math.sin(theta), .030)
            end = (a * math.cos(theta), a * math.sin(theta), c)
            geom(body, "capsule", color, (.004,), fromto=start + end, mass=.002)
        geom(body, "capsule", color, (.006,), fromto=(a, 0, c, a + .035, 0, c), mass=.006)
    elif kind == "grain":
        geom(body, "sphere", color, (a,), (0, 0, a), mass=.001,
             friction="0.65 0.010 0.002", priority=1, solref="0.002 1",
             solimp="0.98 0.995 0.001")
    elif kind == "folded_piece":
        box(body, color, (a, b, .003), (0, 0, .006), mass=.012)
        box(body, color, (a, .003, c / 2), (0, b * .65, c / 2),
            euler=(.45, 0, 0), mass=.007)
    elif kind == "light_box":
        body.set("pos", f"{x} {y} {z + .003}")
        rect_container(body, color, a, b, c, wall=.006)
        for part in body.findall("geom"):
            part.attrib.update(mass=".010", priority="1", solref="0.004 1",
                               solimp="0.98 0.995 0.001")
    elif kind == "box":
        body.set("pos", f"{x} {y} {z + 0.003}")
        rect_container(body, color, a, b, c)
    elif kind in {"bottle", "lid", "can", "tape", "disc"}:
        geom(body, "cylinder", color, (a, c / 2), (0, 0, c / 2), mass=0.055)
        if kind == "bottle":
            geom(body, "cylinder", "white", (a * 0.57, c * 0.13), (0, 0, c * 1.08), mass=0.008)
        if kind == "lid":
            geom(body, "cylinder", "black", (0.014, 0.009), (0, 0, c + 0.009), mass=0.012)
    elif kind == "upright_pen":
        geom(body, "capsule", color, (b,), fromto=(0, 0, b, 0, 0, 2 * a), mass=0.018)
    elif kind == "duck":
        geom(body, "ellipsoid", color, (a, b, c * 0.69), (0, 0, c * 0.69), mass=0.046)
        box(body, color, (a * 0.42, b * 0.57, 0.003), (0, 0, 0.003), mass=0.009)
        geom(body, "sphere", color, (c * 0.58,), (a * 0.50, 0, c * 1.53), mass=0.013)
        geom(body, "ellipsoid", "yellow", (a * 0.25, b * 0.47, c * 0.22),
             (a * 0.98, 0, c * 1.42), mass=0.004)
    elif kind == "banana":
        points = ((-a, b, c), (-a / 2, 0, c), (a / 2, 0, c), (a, b, c))
        for start, end in zip(points[:-1], points[1:], strict=True):
            geom(body, "capsule", color, (c,), fromto=start + end, mass=0.013)
    elif kind == "zip_bag":
        geom(body, "ellipsoid", color, (a, b, c), (0, 0, c), mass=0.028)
        box(body, "pink", (a * 0.68, 0.006, 0.003), (0, b * 0.72, c * 1.64), mass=0.002)
    elif kind == "scoop_spoon":
        geom(body, "capsule", color, (b,), fromto=(-a, 0, b, a - .019, 0, b),
             name=name + "_shaft", mass=.022)
        box(body, color, (.018, .013, .0025), (a, 0, .003), name=name + "_head", mass=.009)
        for sign in (-1, 1):
            box(body, color, (.018, .003, .005), (a, sign * .013, .006),
                euler=(sign * -.40, 0, 0), mass=.003)
        box(body, color, (.003, .015, .005), (a + .019, 0, .006),
            euler=(0, -.40, 0), mass=.003)
    elif kind in {"pen", "spoon", "fork", "brush"}:
        geom(body, "capsule", color, (b,), fromto=(-a, 0, b, a, 0, b), mass=0.018)
        if kind in {"spoon", "fork", "brush"}:
            geom(body, "ellipsoid", color, (a * 0.41, b * 2.3, b), (a, 0, b), mass=0.008)
        elif kind == "pen":
            geom(body, "capsule", "black", (b * 1.04,), fromto=(a * 0.52, 0, b * 1.04, a, 0, b * 1.04), mass=0.004)
    elif kind in {"plush", "fruit", "mouse", "bag", "cable"}:
        geom(body, "ellipsoid", color, (a, b, c), (0, 0, c), mass=0.043)
        if name == "orange_toy_fruit":
            box(body, color, (.013, .013, .003), (0, 0, .003), mass=.006)
    else:
        solid = box(body, color, (a, b, c), (0, 0, c), mass=0.048)
        if kind == "paper" and name == "white_paper":
            solid.attrib.update(priority="1", solref="0.005 1", solimp="0.97 0.995 0.001")


def camera(world, name, pos, target, fovy):
    view = tuple(p - t for p, t in zip(pos, target, strict=True))
    right = (-view[1], view[0], 0)
    up = (-view[2] * right[1], view[2] * right[0], view[0] * right[1] - view[1] * right[0])
    element(world, "camera", name=name, pos=pos, xyaxes=right + up, fovy=fovy)


def build_layout(episode, style, objects, reverse_views):
    layout = ET.Element("mujoco", model=f"DROID 100 - Episode {episode}")
    element(layout, "compiler", angle="radian")
    timestep = .0005 if episode in {50, 71, 90} else .001
    option = element(layout, "option", timestep=timestep, integrator="implicitfast", cone="elliptic")
    element(option, "flag", multiccd="enable")
    visual = element(layout, "visual")
    element(visual, "global", offwidth=960, offheight=540)
    world = element(layout, "worldbody")
    element(world, "light", directional="true", pos=(0, 0, 2), dir=(0.2, 0.3, -1), castshadow="false")
    worktop(world, style, episode)
    for spec in objects:
        prop(world, spec)
    focus = (0.63, 0, 0.23 if style == "wall" else 0.15)
    camera(world, "overview", (-0.38, 1.12, 1.07), focus, 47)
    sides = ((0.28, 0.72, 0.59), (0.32, -0.73, 0.61))
    if reverse_views:
        sides = sides[::-1]
    for index, position in enumerate(sides, 1):
        camera(world, f"exterior_image_{index}_left", position, focus, 62)
    return ET.tostring(layout, encoding="unicode")
