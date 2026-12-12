"""Task instructions and physical goals for the existing procedural DROID layouts."""

from dataclasses import dataclass

from simulation.droid_video_layouts import LAYOUTS


@dataclass(frozen=True)
class Goal:
    """One physical goal, with metres for Cartesian distances and radians for hinges."""

    kind: str
    body: str
    target: str | None = None
    offset: tuple[float, float, float] = (0, 0, 0)
    threshold: float = 0
    grasp: tuple[float, float, float] | None = None
    handle: str | None = None
    upright: bool = False


@dataclass(frozen=True)
class Task:
    instruction: str
    goals: tuple[Goal, ...]
    blockers: tuple[str, ...] = ()
    milestones: tuple[str, ...] = ()


def grasp(body, *, point=None):
    return Goal("grasp", body, grasp=point)


def inside(body, target, offset=(0, 0, 0), *, point=None):
    return Goal("inside", body, target, offset, grasp=point)


def on(body, target, offset=(0, 0, 0), *, point=None, upright=False):
    return Goal("on", body, target, offset, grasp=point, upright=upright)


def near(body, target, offset, *, point=None):
    return Goal("near", body, target, offset, threshold=.05, grasp=point)


def move(body, x=0, y=0, *, point=None):
    return Goal("move", body, offset=(x, y, 0), grasp=point)


def table(body, x, y, *, point=None, tolerance=.045):
    return Goal("table", body, offset=(x, y, 0), threshold=tolerance, grasp=point)


def joint(name, value, tolerance, *, handle=None):
    return Goal("joint", name, offset=(value, 0, 0), threshold=tolerance, handle=handle)


def carry(body, distance, *, point=None):
    return Goal("carry", body, offset=(-distance, 0, 0), grasp=point)


def turn(body, angle, *, target=None):
    return Goal("turn", body, target, (0, 0, angle), threshold=abs(angle) * .65)



# Target offsets are expressed in the receiving body's local frame. Table goals
# use world XY. Directional movements use world deltas, with a projected minimum
# travel checked by the verifier. Joint offsets hold the required joint value.
_GOALS = {
    1: (on("candy_bar", "wall_shelf", (-.04, .11, .26 * .36 + .012)),),
    2: (inside("green_sachet", "gray_bowl"),),
    3: (inside("chips", "sink", (0, -.105, 0)),),
    4: (table("sharpie", .52, -.15),),
    5: (near("green_block", "black_bowl", (-.12, -.038, 0)),),
    6: (table("teal_pen", .51, -.18),),
    7: (Goal("released", "short_orange_piece"),),
    8: (near("red_handle", "vise_base", (-.04, -.13, 0)),),
    9: (inside("yellow_box", "white_box"),),
    10: (move("frying_pan", y=-.13, point=(-.118, 0, .033)),),
    11: (inside("glass", "dishwasher_rack", (0, .085, 0)),),
    12: (on("glass_lid", "black_pot", point=(0, 0, .018)),),
    13: (on("black_object", "white_paper"),),
    14: (grasp("gray_cloth"),),
    15: (on("clear_container", "pantry", (-.016, -.030, .63 * .36 + .012), upright=True),),
    16: (inside("blue_vial", "white_round_dish"),),
    17: (move("plaid_blanket", x=.10),),
    18: (move("blue_cloth", x=.12),),
    19: (inside("yellow_piece", "green_toy"),),
    20: (table("black_lid", .48, .23),),
    21: (inside("rubber_duck", "small_pot"),),
    22: (Goal("released", "duster"),),
    23: (joint("left_switch_toggle_joint", .39, .065),),
    24: (inside("tissues", "rubbish_bin"),),
    25: (inside("middle_fork", "white_rack", (0, .06, 0)),),
    26: (inside("cable", "storage_bin"),),
    27: (inside("bread_slice", "toaster", (-.035, 0, 0)),),
    28: (on("white_book", "tissue_box"),),
    29: (table("yellow_cylinder", .475, -.065),),
    30: (table("beige_sink_insert", .46, -.065),),
    31: (table("white_pack", .55, -.11),),
    32: (near("striped_package", "white_bowl", (-.11, 0, 0)),),
    33: (on("dark_cube", "pink_cube"),),
    34: (near("vaseline", "mirror", (-.30, -.25, 0)),),
    35: (on("gray_towel", "target_bottle"),),
    36: (grasp("white_sheet"),),
    37: (grasp("white_tissue"),),
    38: (move("blue_towel", x=-.12),),
    39: (table("folded_cloth_2", .52, -.10), table("folded_cloth_1", .52, .06)),
    40: tuple(inside(body, "cardboard_box", offset) for body, offset in (
        ("yellow_bottle", (-.06, -.06, 0)), ("orange_object", (-.045, .05, 0)),
        ("blue_package", (.06, -.06, 0)), ("dark_pen", (.05, .06, 0)),
    )),
    42: (turn("dark_object", -.85, target="patterned_pillow"),),
    43: (table("brown_folded_piece", .607, .18),),
    44: (table("green_cube", .52, -.19),),
    45: (grasp("blue_disc"),),
    46: (on("white_bottle", "black_appliance", (-.045, 0, .164), upright=True),),
    47: (turn("clear_clamshell", .75), inside("blue_item", "clear_clamshell")),
    48: (Goal("released", "red_tool"),),
    49: (move("small_clear_cup", y=-.12),),
    50: (Goal("cloth_inside", "pale_towel", "black_box"),),
    51: (grasp("steel_pot", point=(-.059, 0, .042)),),
    52: (inside("spoon", "dish_rack"), joint("faucet_lever_joint", 0, .10)),
    53: (inside("mouse", "microwave", (-.025, 0, 0)),),
    54: (inside("highlighter", "teal_cup"),),
    55: (grasp("white_soft_item"),),
    56: (
        inside("white_towel", "white_basket", (0, -.043, 0)),
        inside("green_marker", "wide_clear_cup"),
        inside("yellow_towel", "white_basket", (0, .043, 0)),
        inside("masking_tape", "wide_clear_cup"),
    ),
    57: (joint("keyboard_key_joint", -.004, .0015),),
    58: (inside("blue_container", "pink_container"),),
    59: (joint("cream_box_button_joint", 0., .0015),),
    61: (grasp("clear_plastic"),),
    62: (grasp("clear_zip_bag", point=(0, .041, .030)),),
    63: (turn("remote", -.7),),
    64: (carry("blue_funnel", .13, point=(.070, 0, .078)),),
    65: (carry("wooden_spoon", .14, point=(-.065, 0, .012)),),
    67: (joint("toy_microwave_door_joint", -.80, .20),),
    68: (table("small_lid", .395, -.125, point=(0, 0, .016)),),
    69: (table("orange_object_1", .58, -.10), table("orange_object_2", .57, .025)),
    70: (move("green_plush", y=.125),),
    71: (on("right_white_cloth", "left_white_cloth"),
         Goal("cloth_fold", "blue_white_cloth", "left_white_cloth")),
    72: (inside("yellow_cup", "red_bowl"), on("red_bowl", "black_appliance", (-.04, -.02, .143), upright=True)),
    73: (table("banana", .56, -.09),),
    75: (move("clear_cup", y=-.14),),
    78: (grasp("food_can"),),
    80: tuple(inside(body, "wood_drawer", offset) for body, offset in (
        ("dark_package", (-.037, -.073, 0)), ("green_sponge", (-.037, .073, 0)),
        ("orange_wrapper", (-.037, 0, 0)),
    )),
    81: (joint("faucet_joint", 0, .10), joint("faucet_lever_joint", .465, .185)),
    82: (joint("carton_lid_joint", .0, .12),),
    84: (near("loose_fork", "white_cutlery_tray", (-.18, -.03, 0)),),
    85: (move("orange_toy_fruit", x=-.090, y=-.055),),
    86: (joint("silver_toaster_lever_joint", 0., .010),),
    87: (joint("transparent_organizer_drawer_joint", .095, .027, handle="organizer_drawer_handle"),),
    88: (table("clear_pot_lid", .63, .18, point=(0, 0, .017)),),
    89: (table("target_small_bottle", .46, -.20),),
    90: (Goal("cloth_inside", "white_towel", "black_basket"),),
    92: (table("metal_pot", .75, .28, point=(-.101, 0, .048)),),
    93: (joint("faucet_joint", 0.0, .10),),
    94: (joint("refrigerator_upper_door_joint", -.95, .20),),
    95: tuple(table(f"letter_tile_{letter}", .51, -.12 + index * .045, tolerance=.012)
              for index, letter in enumerate("acefir")),
    96: (inside("red_marker", "colorless_cup"),),
    97: (
        table("red_seasoning_bottle", .56, .34),
        table("white_seasoning_bottle", .69, .34),
        table("wood_spatula", .52, -.205),
    ),
    98: tuple(table(body, x, y) for body, x, y in (
        ("yellow_cube", .48, -.12), ("teal_cube", .56, -.13),
        ("orange_cube", .66, -.14), ("red_cube", .51, .20),
    )),
    99: (Goal("released", "long_spoon", grasp=(-.041, 0, .011)),),
}

# Only fill in visible task details when the original layout identifies a clear
# object or action. Vague video descriptions remain traceable for follow-up.
_INSTRUCTIONS = {
    5: "把绿色方块移到黑碗旁的桌面。",
    7: "用短橙红件接触长橙红件后松开。",
    8: "把红色把手移到蓝色台钳的近侧。",
    9: "把黄色方盒放进白色纸盒。",
    11: "把透明玻璃杯放进洗碗机的第二排。",
    15: "将灶台旁的透明容器放到橱柜内，与调料瓶同层。",
    16: "把小蓝瓶从白色台面上拿起，放到白色浅托盘内。",
    19: "把黄色玩具零件放进绿色圆形玩具的凹槽。",
    20: "把黑色盖板从底座上滑开并留在桌面。",
    29: "把亮黄色圆柱积木搬到积木堆旁的空处，放下并松开。",
    30: "把米色部件从蓝色玩具水槽里取出，放在水槽近侧的圆桌上。",
    31: "夹起木质小圆桌上的白色扁盒，再放回桌面。",
    33: "把蓝色方块上的深灰方块移到粉色方块上。",
    41: "操作纸杯旁的黑色马克笔，松开后留在桌面。",
    42: "在靠垫上重新摆正黑色遥控器，使它转动后留在同一靠垫上。",
    43: "把棕色折片移过透明杯上方，再放在透明杯后侧、绿色小物旁的桌面。",
    44: "将木托盘里的绿色方块取出并放到圆桌空处。",
    45: "在金属碗和浅盒附近抓起蓝色圆片。",
    46: "把白色瓶子直立放在黑色小家电顶面。",
    47: "转动装有蓝色笔状物的透明包装，使包装和蓝件都留在桌上，蓝件保留在包装内。",
    48: "拿起红柄工具，拨动红碗旁的一组黑色散粒，再放下工具。",
    58: "将蓝杯与粉杯套放，然后松开夹爪。",
    59: "按一下浅色盒旁红色面板的圆钮，然后撤开夹爪。",
    63: "在木台面上转动黑色遥控器，然后松开，保持遥控器平放。",
    64: "抓起蓝色漏斗并朝机械臂方向搬运。演示的释放位置不可见，提交时保持夹持。",
    65: "抓住木勺柄，将木勺从灶台移到靠机械臂的一侧。提交时保持夹持。",
    67: "拉开玩具厨房里银色微波炉的门。",
    68: "取下较小黑锅上的透明盖子并放在圆桌空处。",
    72: "把黄色杯放进红碗，再把红碗放到黑色小家电顶面。",
    80: "把台面上的多件包装连续放进打开的木抽屉。",
    82: "翻开大纸箱盖，再把盖子翻回。",
    85: "把木桌上的橙红色玩具果实移向机械臂一些，放回桌面并松开。",
    86: "压下银色烤面包机的拉杆，然后撤开夹爪。",
    87: "拉开透明多层收纳盒的中层抽屉，松开后保留开启状态。",
    88: "把透明锅盖从大锅上取下并放到灶台空处。",
    99: "拿起长匙拨动黄碗里的彩色散粒，把长匙从碗里取出并放下。演示未标注后续转移容器。",
}

_BLOCKERS = {
    41: "实拍末段马克笔仍在桌面，需确认中间操作和有效终点。",
    76: "场景把透明软袋近似为开口浅盘，封口及袋内操作终点均未定义。",
    79: "演示只有 13 帧，画面没有显示长柄匙受到操作。",
    83: "演示在绿色玩具被抓取的中途结束，未显示结果。",
}

_MILESTONES = {
    48: ("grains_moved_with_tool",),
    99: ("grains_moved_with_tool",),
    7: ("pieces_touched",),
    22: ("board_erased",),
    29: ("object_lifted",),
    31: ("object_lifted",),
    43: ("piece_over_cup",),
    52: ("tap_cycled_then_spoon_placed",),
    59: ("button_pressed",),
    72: ("cup_placed_first",),
    81: ("tap_centered_then_opened",),
    82: ("lid_opened_and_closed",),
    85: ("object_lifted",),
    86: ("lever_pressed",),
}

TASKS = {
    episode: Task(
        _INSTRUCTIONS.get(episode, instruction),
        _GOALS.get(episode, ()),
        (_BLOCKERS[episode],) if episode in _BLOCKERS else (),
        _MILESTONES.get(episode, ()),
    )
    for episode, (_, instruction, _, _) in LAYOUTS.items()
}
