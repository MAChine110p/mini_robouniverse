"""DROID 100 三路关键帧中估计出的初始道具布局，单位为米。"""

# 道具的默认尺寸。盒/平面体用半宽，容器高度和架子高度用全高。
SIZES = {
    "block": (0.022, 0.020, 0.019), "packet": (0.053, 0.034, 0.007),
    "book": (0.10, 0.067, 0.013), "paper": (0.12, 0.080, 0.0015),
    "cloth": (0.094, 0.070, 0.012), "bag": (0.062, 0.051, 0.025),
    "zip_bag": (0.082, 0.057, 0.018),
    "plush": (0.067, 0.047, 0.037), "fruit": (0.036, 0.031, 0.028),
    "duck": (0.037, 0.023, 0.030), "banana": (0.061, 0.026, 0.011),
    "mouse": (0.054, 0.030, 0.020), "cable": (0.053, 0.034, 0.009),
    "pen": (0.055, 0.007, 0), "upright_pen": (0.055, 0.007, 0),
    "spoon": (0.061, 0.005, 0), "fork": (0.064, 0.005, 0),
    "brush": (0.066, 0.012, 0), "bottle": (0.024, 0, 0.113),
    "can": (0.032, 0, 0.101), "lid": (0.072, 0, 0.010),
    "disc": (0.044, 0, 0.012), "tape": (0.043, 0, 0.022),
    "mug": (0.039, 0, 0.083), "cup": (0.036, 0, 0.083),
    "bowl": (0.078, 0, 0.054), "pot": (0.088, 0, 0.072),
    "box": (0.112, 0.092, 0.092), "tray": (0.14, 0.10, 0.026), "bin": (0.14, 0.12, 0.19),
    "panel": (0.007, 0.24, 0.19), "monitor": (0.014, 0.16, 0.12),
    "keyboard": (0.049, 0.126, 0.013), "switch": (0, 0.030, 0.043),
    "shelf": (0.091, 0.23, 0.34), "microwave": (0.126, 0.163, 0.195),
    "microwave_open": (0.126, 0.163, 0.195), "fridge": (0.125, 0.16, 0.44),
    "toaster": (0.073, 0.099, 0.105), "sink_rack": (0.12, 0.12, 0.073),
}


def at(kind, name, color, x, y, z=0.001, *, size=None, yaw=0, pitch=0):
    rotation = (0, pitch, yaw) if pitch else yaw
    return kind, name, color, x, y, z, SIZES[kind] if size is None else size, rotation


# 每项包含台面类型、画面中的关键动作、外部机位是否互换，以及初始道具。
# 缺少原始语言指令时，动作说明按画面估计。
LAYOUTS = {
    1: ("sink", "把糖果条放到第一层架子的左侧", False, (
        at("packet", "candy_bar", "purple", .48, -.19, size=(.047,.015,.006), yaw=.4),
        at("shelf", "wall_shelf", "white", .96, -.15, .16, size=(.075,.23,.26)),
        at("panel", "orange_backsplash", "orange", 1.07, 0, size=(.012,.43,.28)),
        at("cup", "yellow_cup", "yellow", .74, -.29))),
    2: ("wood", "把一包绿色小袋放进灰碗", True, (
        at("bowl", "gray_bowl", "gray", .70,.13),
        at("packet", "green_sachet", "green", .55,-.15, yaw=.6),
        at("packet", "sachet_2", "green", .61,-.26, yaw=-.5),
        at("packet", "sachet_3", "yellow", .78,-.17), at("box", "carton", "cardboard", .96,.27))),
    3: ("sink_double", "把蓝色薯片袋放进水槽", False, (
        at("bag", "chips", "blue", .47,-.17, yaw=.5), at("fruit", "lemon", "yellow", .75,-.24),
        at("panel", "upper_cabinet", "blue", 1.095, 0, .34, size=(.01,.42,.12)))),
    4: ("white", "把杯里的笔放到桌面", True, (
        at("mug", "teal_mug", "cyan", .63,.015, yaw=2.2),
        at("upright_pen", "sharpie", "red", .624,.015,.011),
        at("paper", "blue_tape_line", "blue", .61,-.23,-.001, size=(.29,.009,.001)))),
    5: ("wood", "把绿色方块移向黑碗", True, (
        at("block", "green_block", "green", .49,-.13),
        at("bowl", "black_bowl", "black", .76,.07),
        at("panel", "dark_backdrop", "black", 1.06,0,size=(.01,.43,.25)))),
    6: ("round", "把碗里的笔取出放到白色圆桌", False, (
        at("bowl", "silver_bowl", "steel", .70,.06),
        at("pen", "teal_pen", "cyan", .70,.06,.008))),
    7: ("wood", "抓取桌上的红色条形物", True, (
        at("block", "long_orange_piece", "orange", .60,-.095,size=(.075,.018,.016),yaw=.2),
        at("block", "short_orange_piece", "red", .48,.020,size=(.029,.018,.019),yaw=-.2),
        at("cup", "blue_cup", "blue", .64,.12), at("cup", "orange_cup", "orange", .71,-.18),
        at("bowl", "red_bowl", "red", .82,.17), at("tray", "black_tray", "black", .91,-.175),
        at("block", "green_block", "green", .70,.27), at("bottle", "clear_bottle", "glass", .90,.31))),
    8: ("black", "将红色把手移向蓝色台钳", False, (
        at("tray", "vise_base", "blue", .68,.04,size=(.102,.066,.026)),
        at("block", "vise_jaw_left", "blue", .665,.083,.003,size=(.080,.016,.018)),
        at("block", "vise_jaw_right", "blue", .665,-.003,.003,size=(.080,.016,.018)),
        at("block", "red_handle", "red", .488,.03,size=(.08,.015,.016)),
        at("cup", "blue_cup", "blue", .61,-.18), at("tray", "orange_tray", "orange", .91,.24))),
    9: ("round", "把黄色方盒移向白色纸盒", True, (
        at("block", "yellow_box", "yellow", .53,.08,size=(.033,.029,.035)),
        at("box", "white_box", "white", .75,.16,size=(.082,.071,.087)),
        at("block", "black_piece", "black", .51,-.08), at("bag", "wrappers", "gray", .61,-.17))),
    10: ("stove", "把平底锅向右移动", False, (
        at("pot", "frying_pan", "black", .52,.20,size=(.109,0,.041)),
        at("bottle", "oil_bottle", "gray", .93,-.33), at("can", "steel_can", "steel", .96,.30))),
    11: ("counter", "把玻璃杯移到洗碗机的第二排", True, (
        at("sink_rack", "dishwasher_rack", "steel", .52,.02,size=(.21,.17,.086)),
        at("cup", "glass", "glass", .41,-.09,.009),
        at("disc", "plate_1", "white", .84,.19,size=(.091,0,.012)),
        at("disc", "plate_2", "white", .84,-.09,size=(.083,0,.012)))),
    12: ("round", "拿起透明锅盖并盖到黑锅", True, (
        at("pot", "black_pot", "black", .69,.02,size=(.105,0,.095)),
        at("lid", "glass_lid", "glass", .48,-.17,size=(.107,0,.009)),
        at("can", "metal_can", "steel", .63,.25), at("disc", "coaster", "white", .90,.02))),
    13: ("wood", "把条纹毛巾上的黑色物体移到右侧白纸", True, (
        at("cloth", "striped_towel", "green", .59,.12,yaw=.23),
        at("brush", "black_object", "black", .59,.12,.026,yaw=-.6),
        at("paper", "white_paper", "white", .71,-.18,yaw=-.18),
        at("mug", "white_mug", "white", .90,.23), at("tray", "utensil_drawer", "black", .39,-.08))),
    14: ("counter", "抓取台面一侧的深色软物", False, (
        at("cloth", "gray_cloth", "gray", .56,-.11), at("box", "carton", "cardboard", .82,.11),
        at("bottle", "water_bottle", "glass", .68,.24), at("bottle", "bottle_2", "blue", .80,-.22))),
    15: ("stove", "将灶台旁的透明容器放入橱柜", True, (
        at("cup", "clear_container", "glass", .56,-.16,size=(.043,0,.070)),
        at("shelf", "pantry", "white", .90,.08,.04,size=(.092,.23,.63)),
        at("can", "pantry_tin", "orange", .85,.14,.280),
        at("bottle", "pantry_bottle", "green", .85,-.04,.280,size=(.024,0,.085)))),
    16: ("white", "操作白色台面上的小蓝瓶", False, (
        at("bottle", "blue_vial", "blue", .54,-.055,size=(.015,0,.052)),
        at("tray", "white_round_dish", "white", .73,-.19,size=(.11,.07,.012)),
        at("cup", "cup_stack", "white", .85,.15,size=(.054,0,.24)),
        at("packet", "white_packet", "white", .61,.18), at("panel", "back_wall", "gray", 1.08,0))),
    17: ("wood", "把格纹布拉过小桌桌面", False, (
        at("cloth", "plaid_blanket", "yellow", .46,.065,size=(.17,.23,.020),yaw=.35),
        at("cloth", "plaid_fold", "black", .47,.064,.043,size=(.12,.15,.014),yaw=.35))),
    18: ("wood", "抓取灰蓝布料并移向木桌", True, (
        at("cloth", "blue_cloth", "blue", .53,-.075,size=(.12,.15,.015)),
        at("shelf", "wood_hutch", "wood", .98,0,size=(.11,.36,.33)), at("paper", "paper", "white", .74,.22))),
    19: ("white", "操作白桌上的彩色玩具零件", True, (
        at("bowl", "green_toy", "green", .67,.05,size=(.066,0,.034)), at("block", "yellow_piece", "yellow", .53,.09),
        at("block", "blue_cube", "blue", .68,-.08), at("block", "orange_piece", "orange", .76,-.07),
        at("disc", "purple_disc", "purple", .76,.16), at("disc", "green_disc", "green", .54,-.17))),
    20: ("white", "把黑色盖板滑离底座", True, (
        at("tray", "black_base", "black", .59,.08,size=(.085,.054,.010)),
        at("block", "black_lid", "black", .59,.08,.012,size=(.078,.047,.005)),
        at("can", "small_bottle", "white", .73,-.10,size=(.016,0,.050)),
        at("lid", "round_cap", "black", .55,-.03,size=(.014,0,.008)))),
    21: ("wood", "把橙色橡皮鸭放进金属锅", True, (
        at("duck", "rubber_duck", "orange", .52,-.13),
        at("pot", "small_pot", "steel", .73,.10,size=(.058,0,.061)))),
    22: ("wood", "用黑色板擦擦白板", True, (
        at("block", "duster", "black", .48,.14,size=(.048,.024,.013),yaw=.1),
        at("wipe_board", "whiteboard", "white", .65,-.09,size=(.13,.112,.004)), at("bottle", "small_bottle", "glass", .80,.13))),
    23: ("wall", "关闭左侧墙面开关", False, (
        at("switch", "left_switch", "cardboard", .78,.075,.36), at("switch", "right_switch", "white", .78,-.014,.36))),
    24: ("counter", "把台面纸巾移到垃圾桶", True, (
        at("cloth", "tissues", "white", .53,-.06,size=(.057,.043,.009),yaw=.6),
        at("bin", "rubbish_bin", "black", .18,.18,-.33,size=(.12,.105,.27)),
        at("bin", "recycling_bin", "black", .18,-.34,-.33,size=(.12,.083,.27)),
        at("cup", "clear_pitcher", "glass", .81,.18,size=(.059,0,.13)))),
    25: ("counter", "将中间的叉子放进白色沥水架中部", False, (
        at("sink_rack", "white_rack", "white", .78,.08,size=(.17,.143,.065)),
        at("fork", "middle_fork", "steel", .54,-.05,yaw=1.5),
        at("fork", "left_fork", "steel", .51,.02,yaw=1.35),
        at("fork", "right_fork", "steel", .51,-.12,yaw=1.5), at("cloth", "striped_towel", "gray", .75,-.21))),
    26: ("counter", "把黑色电线放进储物盒", False, (
        at("cable", "cable", "black", .48,-.06), at("box", "storage_bin", "white", .73,.06),
        at("shelf", "wire_shelves", "steel", .98,0,.07,size=(.095,.32,.40)),
        at("box", "orange_bin", "orange", .95,.17,.475))),
    27: ("counter", "把面包插入银色烤面包机", True, (
        at("toaster", "toaster", "steel", .76,.005),
        at("tray", "glass_dish", "glass", .498,-.12,size=(.112,.081,.026)),
        at("book", "bread_slice", "cardboard", .55,-.12,.051,size=(.044,.039,.008),pitch=1.5707963),
        at("book", "bread_slice_2", "wood", .447,-.12,.006,size=(.048,.038,.007)))),
    28: ("black", "把白书放在纸巾盒上", True, (
        at("book", "white_book", "white", .57,-.16,yaw=.24),
        at("block", "tissue_box", "gray", .68,.10,size=(.065,.047,.061)),
        at("cloth", "tissue", "white", .68,.10,.123,size=(.037,.030,.007)))),
    29: ("wood", "抓取桌上散落的彩色积木", True, (
        at("tray", "yellow_tray", "yellow", .75,-.19),
        at("block", "blue_cube", "blue", .57,.02), at("block", "orange_cube", "orange", .64,.06),
        at("block", "green_cube", "green", .56,.12), at("block", "red_cube", "red", .66,.15),
        at("disc", "yellow_cylinder", "yellow", .50,.085,size=(.022,0,.048)),
        at("block", "cyan_cube", "cyan", .52,.19),
        at("box", "toy_box", "blue", .93,.18))),
    30: ("round", "操作蓝色玩具水槽里的部件", False, (
        at("tray", "toy_sink", "blue", .66,.03,size=(.14,.11,.050)),
        at("cup", "green_insert", "green", .72,.066,.008,size=(.032,0,.055)),
        at("block", "beige_sink_insert", "cardboard", .597,.005,.006,size=(.033,.023,.013)),
        at("disc", "orange_toy", "orange", .53,-.19), at("block", "cyan_toy", "cyan", .75,.18))),
    31: ("round_wood", "拾取小桌上的白色扁盒", True, (
        at("packet", "white_pack", "white", .55,-.11,size=(.047,.025,.010)),
        at("box", "carton", "cardboard", .77,.13), at("bottle", "glue", "blue", .63,.19,size=(.016,0,.066)),
        at("pen", "blue_pen", "blue", .62,-.22,yaw=.7), at("cloth", "blanket", "gray", .92,-.12,size=(.09,.1,.015)))),
    32: ("sink_double", "把长条包装移向水槽旁的白碗", True, (
        at("packet", "striped_package", "green", .52,-.16,yaw=.6),
        at("packet", "dark_sponge", "green", .40,-.28), at("bowl", "white_bowl", "white", .74,-.20),
        at("pot", "kettle", "black", .94,-.30))),
    33: ("round", "把蓝色方块上的深灰方块移到粉色方块上", False, (
        at("block", "green_cube", "green", .60,.10), at("block", "blue_cube", "blue", .60,.10,.040),
        at("block", "dark_cube", "gray", .60,.10,.080),
        at("block", "orange_cube", "orange", .64,-.15), at("block", "pink_cube", "pink", .64,-.15,.040))),
    34: ("sink", "把蓝色凡士林罐移近镜面", True, (
        at("can", "vaseline", "blue", .52,-.16,size=(.030,0,.045)),
        at("panel", "mirror", "glass", 1.06,0,size=(.012,.38,.28)),
        at("packet", "blue_packet", "blue", .67,-.29), at("bottle", "green_bottle", "green", .92,-.13))),
    35: ("counter", "把灰色毛巾放到右边的瓶子上", False, (
        at("cloth", "gray_towel", "gray", .51,-.15), at("bottle", "target_bottle", "glass", .75,-.17),
        at("bottle", "blue_bottle", "blue", .91,.17), at("box", "cardboard_box", "cardboard", .72,.17))),
    36: ("round_wood", "在圆桌上拾取白色薄片", True, (
        at("paper", "white_sheet", "white", .47,.05,size=(.064,.052,.0015),yaw=.6),
        at("bowl", "blue_bowl", "blue", .63,.10), at("bowl", "yellow_bowl", "yellow", .68,-.12),
        at("spoon", "yellow_spoon", "yellow", .51,-.17), at("spoon", "green_spoon", "green", .77,-.23),
        at("fruit", "orange_object", "orange", .85,.11), at("tray", "napkin_tray", "cardboard", .83,.23,size=(.07,.06,.02)))),
    37: ("white", "夹取白色台面上的纸巾", True, (
        at("cloth", "white_tissue", "white", .53,-.035,size=(.055,.046,.006)),
        at("cup", "green_cup", "green", .71,-.17), at("bottle", "white_bottle", "white", .73,.08),
        at("panel", "vertical_holder", "steel", .90,-.23,size=(.014,.105,.14)))),
    38: ("bed", "拉动床上的蓝色布料", False, (
        at("cloth", "blue_towel", "cyan", .63,.12,size=(.17,.13,.014),yaw=-.34),
        at("block", "black_case", "black", .85,-.23,size=(.12,.07,.04)))),
    39: ("white", "取出左侧白盒里的两件折叠白布", False, (
        at("box", "left_white_box", "white", .70,.17,size=(.13,.098,.075)),
        at("cloth", "folded_cloth_1", "white", .69,.17,.008,size=(.084,.062,.010)),
        at("cloth", "folded_cloth_2", "white", .69,.17,.029,size=(.083,.062,.010)),
        at("cloth", "table_cloth", "white", .61,-.18), at("monitor", "large_monitor", "black", 1.00,-.05))),
    40: ("wood", "把桌上的物品放进纸箱", False, (
        at("box", "cardboard_box", "cardboard", .68,.11,size=(.13,.12,.20)),
        at("bottle", "yellow_bottle", "yellow", .53,-.15), at("fruit", "orange_object", "orange", .50,.24),
        at("packet", "blue_package", "blue", .72,-.21), at("pen", "dark_pen", "black", .63,-.29))),
    41: ("wood", "在纸杯旁抓取黑色马克笔", True, (
        at("pen", "black_marker", "black", .53,-.10,yaw=.2), at("cup", "paper_cup", "cardboard", .68,-.04),
        at("cup", "rear_cup", "black", .91,.12))),
    42: ("sofa", "在靠垫之间抓取深色物体", False, (
        at("cloth", "left_cushion", "cardboard", .74,.22,size=(.13,.14,.041),yaw=.2),
        at("cloth", "patterned_pillow", "white", .73,-.14,size=(.14,.13,.050),yaw=-.17),
        at("block", "dark_object", "black", .645,-.13,.104,size=(.05,.026,.014)))),
    43: ("white", "在透明杯旁拾取黄色小球", True, (
        at("fruit", "yellow_ball", "yellow", .55,.15,size=(.028,.028,.028)),
        at("folded_piece", "brown_folded_piece", "cardboard", .53,-.035,size=(.019,.013,.017),yaw=.25),
        at("cup", "clear_cup", "glass", .67,.06), at("bowl", "dark_bowl", "black", .83,.26),
        at("fruit", "green_ball", "green", .69,.27), at("packet", "green_wrapper", "green", .57,-.11))),
    44: ("round", "在彩色零件和木托盘间搬动方块", True, (
        at("tray", "wood_tray", "wood", .75,-.13,size=(.15,.095,.026)),
        at("block", "green_cube", "green", .72,-.11,.008), at("block", "pink_cube", "pink", .80,-.16,.008),
        at("block", "yellow_cube", "yellow", .83,-.10,.008), at("bowl", "green_bowl", "green", .52,-.07),
        at("fruit", "orange_toy", "orange", .59,.13), at("block", "black_cube", "black", .70,.20))),
    45: ("counter", "在金属碗和浅盒附近抓取小物件", True, (
        at("bowl", "metal_bowl", "steel", .64,.14), at("tray", "shallow_box", "wood", .80,-.10),
        at("disc", "blue_disc", "blue", .57,-.06), at("packet", "red_packet", "red", .54,.25),
        at("fruit", "tan_toy", "cardboard", .79,-.08,.010))),
    46: ("counter", "把白色瓶子放到黑色小家电顶面", False, (
        at("microwave", "microwave", "black", .92,.19), at("bowl", "black_bowl", "black", .92,.18,.196),
        at("panel", "black_appliance", "black", .77,-.083,size=(.090,.080,.082)),
        at("bottle", "white_bottle", "white", .53,-.12), at("bottle", "orange_bottle", "orange", .62,.04),
        at("lid", "pot_lid", "steel", .80,-.285,size=(.104,0,.012)))),
    47: ("wood", "在黑盒旁操作透明包装里的蓝色笔状物", True, (
        at("book", "black_case", "black", .58,.13,size=(.09,.08,.022),yaw=.25),
        at("light_box", "clear_clamshell", "glass", .59,-.075,size=(.069,.037,.019)),
        at("pen", "blue_item", "blue", .59,-.075,.012,size=(.041,.006,0),yaw=.12), at("keyboard", "keyboard", "black", .97,.16))),
    48: ("round", "在红碗旁操作红柄工具", True, (
        at("spoon", "red_tool", "red", .49,.12,yaw=1.2), at("bowl", "red_bowl", "red", .66,.10),
        at("bowl", "red_bowl_2", "red", .73,-.11), at("cup", "metal_cup", "steel", .88,.12),
        at("box", "clear_container", "glass", .64,-.25,size=(.07,.048,.045)),
        *tuple(at("grain", f"dark_grain_{i}", "black", .59 + .012 * (i % 5),
                  -.021 + .012 * (i // 5), size=(.004,0,0)) for i in range(15)))),
    49: ("white", "移动桌上的小型透明容器", False, (
        at("cup", "small_clear_cup", "glass", .57,.05,size=(.022,0,.048)),
        at("can", "white_can", "white", .67,.11,size=(.025,0,.080)),
        at("can", "dark_can", "black", .70,-.06), at("sink_rack", "gray_sorter", "gray", .89,-.21),
        at("spoon", "tool", "steel", .56,.27))),
    50: ("wood", "把桌上的浅色毛巾放进黑盒", False, (
        at("flex_cloth", "pale_towel", "white", .49, -.15, size=(.132, .097, .012), yaw=.28),
        at("box", "black_box", "black", .73, .10, size=(.083, .076, .105)),
        at("panel", "back_partition", "gray", 1.07, .03, size=(.013, .35, .29)))),
    51: ("wood", "在蓝布和绿色布旁抓取金属小锅", False, (
        at("pot", "steel_pot", "steel", .57, -.025, size=(.050, 0, .051)),
        at("cloth", "cyan_cloth", "cyan", .72, .11, size=(.13, .082, .009), yaw=.3),
        at("cloth", "green_cloth", "green", .44, -.18, size=(.094, .061, .010), yaw=-.32),
        at("block", "orange_clamp", "orange", .69, -.24, size=(.035, .013, .012), yaw=.85),
        at("keyboard", "keyboard", "black", .91, -.24, yaw=.22))),
    52: ("sink_laundry", "开关水龙头，再把勺子放进沥水架", False, (
        at("spoon", "spoon", "steel", .62, .095, -.126, yaw=.66),
        at("cup", "purple_cup", "purple", .63, .22, -.123, size=(.026, 0, .058)),
        at("tray", "dish_rack", "gray", .715, -.255, size=(.145, .087, .055), yaw=.66),
        at("packet", "yellow_sponge", "yellow", .40, .25, size=(.034, .024, .012)))),
    53: ("round_wood", "把电脑鼠标放进微波炉", True, (
        at("mouse", "mouse", "black", .54, -.11, yaw=.4),
        at("microwave_open", "microwave", "gray", .85, .09, size=(.113, .145, .158)),
        at("bowl", "red_dish", "red", .43, .23, size=(.068, 0, .034)))),
    54: ("wood", "把荧光色马克笔放进蓝绿色杯子", False, (
        at("pen", "highlighter", "yellow", .52, -.08, size=(.057, .010, 0), yaw=-.29),
        at("cup", "teal_cup", "cyan", .72, -.045, size=(.041, 0, .102)),
        at("monitor", "monitor", "black", .94, .08, yaw=-.13),
        at("keyboard", "keyboard", "black", .77, .23, yaw=.18),
        at("paper", "purple_pad", "purple", .68, -.27, size=(.088, .065, .002)))),
    55: ("round", "在白圆桌上抓取带红色印记的白色软物", True, (
        at("cloth", "white_soft_item", "white", .51, .01, size=(.10, .061, .008), yaw=-.4),
        at("cloth", "black_cloth", "black", .80, -.13, size=(.11, .074, .015), yaw=.25))),
    56: ("black", "将白毛巾和黄毛巾放进筐，马克笔和胶带放进杯", False, (
        at("box", "white_basket", "white", .79, .16, size=(.145, .112, .073)),
        at("cloth", "white_towel", "white", .47, -.16, size=(.076, .062, .012), yaw=.26),
        at("cloth", "yellow_towel", "yellow", .55, .013, size=(.075, .058, .015), yaw=-.4),
        at("cup", "wide_clear_cup", "glass", .73, -.13, size=(.061, 0, .109)),
        at("pen", "green_marker", "green", .51, -.26, yaw=.9),
        at("tape", "masking_tape", "white", .56, .17, size=(.037, 0, .021)),
        at("cup", "blue_cup", "blue", .93, -.28, size=(.047, 0, .123)))),
    57: ("wood", "按下黑色键盘上的一个按键", True, (
        at("keyboard", "keyboard", "black", .57, -.05, size=(.071, .167, .013), yaw=.24),
        at("monitor", "monitor", "black", .83, .20, size=(.014, .19, .134), yaw=.37),
        at("shelf", "wood_hutch", "wood", .99, -.08, size=(.081, .229, .33)),
        at("cup", "purple_cup", "purple", .78, -.30, size=(.029, 0, .056)),
        at("bottle", "small_bottle", "yellow", .71, -.28, size=(.018, 0, .070)))),
    58: ("white", "抓取冰箱门架上的蓝色容器", False, (
        at("fridge", "refrigerator", "white", .98, -.17, size=(.092, .18, .46)),
        at("sink_rack", "door_rack", "white", .64, .095, .164, size=(.080, .138, .046)),
        at("cup", "blue_container", "cyan", .625, .050, .171, size=(.024, 0, .046)),
        at("cup", "pink_container", "pink", .645, .145, .171, size=(.038, 0, .057)),
        at("shelf", "pantry_shelf", "white", .96, .24, size=(.07, .116, .30)))),
    59: ("wood", "在浅色盒边抓取红色物件", True, (
        at("button_box", "cream_box", "white", .66, .055, size=(.090, .074, .083)),
        at("cloth", "green_cloth", "green", .45, -.20, size=(.106, .086, .009)),
        at("block", "yellow_item", "yellow", .63, -.14, size=(.041, .019, .011), yaw=.42),
        at("pen", "orange_item", "orange", .85, .25, size=(.032, .008, 0), yaw=.8))),
    61: ("wood", "在纸箱旁抓取透明塑料件", False, (
        at("box", "cardboard_box", "cardboard", .73, .105, size=(.146, .113, .178)),
        at("bag", "clear_plastic", "glass", .53, -.13, size=(.092, .057, .014), yaw=.2),
        at("bottle", "green_bottle", "green", .53, .125, size=(.021, 0, .102)),
        at("packet", "blue_package", "blue", .83, -.23, size=(.105, .055, .022)),
        at("fruit", "orange_object", "orange", .42, .215))),
    62: ("white", "在开口纸盒里抓取带粉色封口的透明袋", False, (
        at("box", "open_carton", "cardboard", .70, -.13, size=(.118, .097, .089)),
        at("zip_bag", "clear_zip_bag", "glass", .70, -.13, .009, yaw=.2),
        at("cup", "orange_cup", "orange", .56, .17), at("can", "orange_container", "orange", .86, .28),
        at("bottle", "dish_soap", "cyan", .68, .25, size=(.019, 0, .090)),
        at("box", "blue_caddy", "cyan", .90, .10, size=(.070, .061, .046)))),
    63: ("wood", "抓取木台面上的黑色遥控器", False, (
        at("block", "remote", "black", .61, -.11, size=(.098, .032, .012), yaw=.27),
        at("block", "tissue_box", "cyan", .69, .14, size=(.056, .054, .060)),
        at("cloth", "gray_tissue", "gray", .69, .14, .122, size=(.031, .028, .009)),
        at("panel", "wood_panel", "wood", .97, .05, size=(.015, .35, .265)))),
    64: ("wood", "操作桌边的蓝色杯状物", True, (
        at("funnel", "blue_funnel", "blue", .56, -.09, size=(.047,.012,.075), yaw=-.3),
        at("bottle", "clear_bottle", "glass", .71, -.21, size=(.035, 0, .133)),
        at("cup", "white_cup", "white", .90, -.08), at("pot", "black_container", "black", .59, .15),
        at("paper", "striped_mat", "green", .48, .16, -.001, size=(.13, .089, .001)),
        at("box", "wire_dish", "gray", .80, .16, size=(.10, .084, .026)))),
    65: ("stove", "在灶台旁操作木勺", True, (
        at("spoon", "wooden_spoon", "wood", .61, -.135, yaw=.66, size=(.089, .012, 0)),
        at("cloth", "blue_cloth", "blue", .87, .21, size=(.098, .076, .016), yaw=-.3),
        at("pot", "metal_pot", "steel", .86, -.20, size=(.082, 0, .057)),
        at("shelf", "spice_rack", "white", 1.01, .06, .12, size=(.058, .22, .29)),
        at("can", "spice_jar", "gray", 1.0, -.01, .237, size=(.022, 0, .056)))),
    67: ("stove", "在玩具厨房里操作微波炉门面", False, (
        at("microwave", "toy_microwave", "steel", .90, -.11, .21, size=(.094, .141, .151)),
        at("panel", "toy_cabinet_back", "white", 1.02, .065, size=(.017, .32, .223)),
        at("fridge", "toy_fridge", "steel", .91, .27, size=(.108, .11, .45)),
        at("pot", "black_pan", "black", .57, -.24, size=(.068, 0, .035)),
        at("tray", "upper_shelf", "white", .93, .088, .147, size=(.065, .054, .009)),
        at("bowl", "red_bowl", "red", .93, .088, .152, size=(.041, 0, .044)),
        at("bag", "blue_item", "cyan", .51, .09, size=(.037, .025, .015)))),
    68: ("round", "取下较小黑锅上的透明盖子", True, (
        at("pot", "small_pot", "black", .58, .08, size=(.071, 0, .058)),
        at("lid", "small_lid", "glass", .58, .08, .066, size=(.082, 0, .008)),
        at("pot", "large_pot", "black", .78, -.08, size=(.109, 0, .093), yaw=.42),
        at("bowl", "steel_bowl", "steel", .90, .12, size=(.054, 0, .038)),
        at("disc", "white_rest", "white", .51, -.19), at("cup", "metal_cup", "steel", .75, .23, size=(.030, 0, .068)))),
    69: ("wood", "把拉出的小桌上的橙色物件移到电脑桌", False, (
        at("panel", "pullout_table", "wood", .39, -.205, .004, size=(.154, .109, .014), yaw=-.16),
        at("block", "orange_object_1", "orange", .43, -.235, .033, size=(.025, .018, .029)),
        at("block", "orange_object_2", "orange", .35, -.155, .033, size=(.025, .021, .021)),
        at("monitor", "monitor", "black", .86, .09, size=(.017, .196, .146)),
        at("keyboard", "keyboard", "black", .71, .12, yaw=.12),
        at("paper", "green_note", "green", .52, .23, size=(.060, .037, .002), yaw=.49))),
    70: ("round", "把绿色毛绒玩具向左移动", True, (
        at("plush", "green_plush", "green", .57, .065, .006, size=(.047, .035, .029)),
        at("tray", "white_tray", "white", .61, .095, size=(.13, .112, .025)),
        at("fruit", "yellow_toy", "yellow", .68, .124, .006, size=(.026, .021, .021)),
        at("cup", "gray_cup", "gray", .81, .10, size=(.030, 0, .064)),
        at("plush", "blue_toy", "cyan", .64, -.13, size=(.037, .029, .028)))),
    71: ("bed", "把右侧白衣物移到左边，再把蓝白衣物叠到左侧衣堆上", True, (
        at("cloth", "right_white_cloth", "white", .59, -.19, size=(.100, .103, .016), yaw=.31),
        at("flex_cloth", "blue_white_cloth", "cyan", .65, -.10, .037, size=(.081, .062, .014), yaw=-.23),
        at("cloth", "left_dark_cloth", "blue", .62, .15, size=(.144, .106, .015), yaw=.25),
        at("cloth", "left_white_cloth", "white", .63, .15, .034, size=(.094, .069, .012), yaw=.14),
        at("panel", "bed_footboard", "wood", .24, .26, size=(.021, .151, .08)))),
    72: ("white", "在小家电之间移动红色小碗", False, (
        at("bowl", "red_bowl", "red", .51, -.11, size=(.058, 0, .040)),
        at("cup", "yellow_cup", "yellow", .55, .015, size=(.023, 0, .047)),
        at("bowl", "green_bowl", "green", .53, -.245, size=(.044, 0, .042)),
        at("toaster", "silver_toaster", "steel", .81, -.12, yaw=-.18),
        at("microwave", "black_appliance", "black", .695, .163, size=(.105, .107, .143), yaw=.18),
        at("cloth", "white_cloth", "white", .68, -.315, size=(.089, .059, .008), yaw=.15))),
    73: ("round", "把黄色香蕉形物件从水果托盘移到圆桌", False, (
        at("tray", "wood_fruit_tray", "wood", .76, .105, size=(.128, .106, .031), yaw=.10),
        at("banana", "banana", "yellow", .73, .113, .006, yaw=.82),
        at("fruit", "red_fruit", "red", .812, .172, .006, size=(.027, .025, .023)),
        at("fruit", "orange_fruit", "orange", .816, .077, .006, size=(.024, .024, .022)),
        at("fruit", "yellow_fruit", "yellow", .505, .067, size=(.026, .024, .021)))),
    75: ("glass", "把透明杯移到右边", True, (
        at("cup", "clear_cup", "glass", .59, -.035, size=(.040, 0, .068)),
        at("paper", "white_label_near", "white", .44, .16, size=(.039, .026, .001)),
        at("paper", "white_label_far", "white", .82, -.14, size=(.038, .024, .001)))),
    76: ("wood", "操作木桌上透明袋内的深色物件", False, (
        at("tray", "clear_package", "glass", .65, .025, size=(.088, .067, .038), yaw=.35),
        at("cable", "black_object", "black", .65, .025, .009, size=(.044, .025, .018), yaw=.35),
        at("packet", "yellow_tab", "yellow", .40, .31, size=(.021, .010, .002)),
        at("panel", "gray_backdrop", "gray", 1.08, .02, size=(.013, .42, .24)))),
    78: ("wood", "在木台面上抓取小食品罐", True, (
        at("can", "food_can", "white", .62, -.08, size=(.035, 0, .084)),
        at("bowl", "orange_bowl", "orange", .67, .11, size=(.070, 0, .039)),
        at("spoon", "black_ladle", "black", .52, .11, yaw=.91),
        at("tray", "large_pan", "black", .86, -.24, size=(.15, .12, .042)),
        at("fruit", "pumpkin", "orange", .84, .28, size=(.074, .060, .055)),
        at("cup", "clear_cup", "glass", .94, .025), at("cup", "pink_cup", "pink", .64, -.28),
        at("packet", "food_packet", "white", .53, -.235, yaw=-.48))),
    79: ("white", "在白色台面和深色杯内操作长柄匙", False, (
        at("bowl", "dark_cup", "black", .57, -.095, size=(.055, 0, .052)),
        at("spoon", "dark_spoon", "black", .57, -.095, .010, size=(.022, .004, 0), yaw=.75),
        at("tray", "shallow_wood_box", "wood", .69, .11, size=(.090, .076, .036)),
        at("bottle", "printed_bottle", "white", .47, .24, size=(.028, 0, .114)),
        at("disc", "white_cap", "white", .62, .006, size=(.022, 0, .008)),
        at("cup", "paper_towel_roll", "white", .89, .28, size=(.060, 0, .22)),
        at("packet", "yellow_wrapper", "yellow", .47, -.27, size=(.032, .018, .003)),
        at("packet", "red_wrapper", "red", .82, -.22, size=(.035, .022, .007)))),
    80: ("sink_double", "在水槽旁拾取白色台面上的深色包装", True, (
        at("packet", "dark_package", "black", .59, -.24, size=(.058, .026, .009), yaw=.25),
        at("packet", "orange_wrapper", "orange", .73, -.31, size=(.051, .022, .006), yaw=.6),
        at("packet", "green_sponge", "green", .78, -.17, size=(.042, .027, .011)),
        at("drawer_tray", "wood_drawer", "wood", .37, -.235, -.101, size=(.105,.128,.056)),
        at("can", "red_can", "red", .43, -.17, size=(.030, 0, .081)),
        at("bowl", "black_bowl", "black", .96, -.105, size=(.063, 0, .047)),
        at("bottle", "soap_dispenser", "glass", .95, .19, size=(.021, 0, .136)),
        at("panel", "upper_cabinets", "blue", 1.07, 0, .27, size=(.018, .37, .13)))),
    81: ("sink", "把龙头出水管从右侧转到中央，再打开龙头", False, (
        at("bin", "blue_bin", "blue", .41, .56, -.73, size=(.13, .11, .61)),
        at("cloth", "white_towel", "white", .93, -.13, size=(.092, .066, .006)),
        at("sink_rack", "draining_rack", "steel", .97, .24, size=(.090, .080, .044)))),
    82: ("wood", "在工具台的双层白色孔板旁拿起浅色木块", True, (
        at("block", "pale_wood_block", "cardboard", .62, -.18, size=(.051, .025, .015)),
        at("hinged_carton", "open_lid_carton", "cardboard", .50, .16, size=(.105, .092, .060), yaw=.17),
        at("panel", "pegboard_front", "white", .74, .10, size=(.012, .145, .132)),
        at("panel", "pegboard_back", "white", .85, .10, size=(.012, .145, .132)),
        at("cup", "clear_hardware_cup", "glass", .59, -.035, size=(.032, 0, .045)),
        at("disc", "clear_cap", "glass", .72, -.27, size=(.035, 0, .008)))),
    83: ("white", "在白桌上操作绿色圆形玩具与彩色零件", True, (
        at("bowl", "green_toy", "green", .64, .02, size=(.081, 0, .029)),
        at("block", "yellow_piece", "yellow", .643, .018, .010, size=(.015, .015, .009)),
        at("disc", "purple_disc", "purple", .63, -.14, size=(.043, 0, .018)),
        at("disc", "red_disc", "red", .80, .16, size=(.031, 0, .015)),
        at("disc", "blue_disc", "blue", .72, .14, size=(.030, 0, .015)),
        at("disc", "yellow_disc", "yellow", .74, -.12, size=(.033, 0, .015)),
        at("disc", "green_disc", "green", .78, -.21, size=(.022, 0, .012)),
        at("block", "teal_cube", "cyan", .56, .19), at("block", "dark_blue_cube", "blue", .48, .13),
        at("fruit", "orange_shape", "orange", .51, -.18, size=(.022, .022, .020)),
        at("block", "lime_cube", "green", .81, .02))),
    84: ("round_black", "在黑色圆桌上捡起餐叉，移向白色餐具盒", True, (
        at("tray", "white_cutlery_tray", "white", .78, .10, size=(.142, .093, .032), yaw=.12),
        at("fork", "loose_fork", "steel", .53, -.07, yaw=.35),
        at("fork", "second_fork", "steel", .55, -.16, yaw=.10),
        at("spoon", "loose_spoon", "steel", .51, .04, yaw=-.18),
        at("spoon", "tray_spoon", "steel", .78, .094, .009, yaw=.12),
        at("fork", "tray_fork", "steel", .78, .134, .009, yaw=.12),
        at("bowl", "metal_bowl", "steel", .49, .24, size=(.064, 0, .049)),
        at("cloth", "blue_cloth", "blue", .78, -.19, size=(.078, .060, .008)))),
    85: ("wood", "抓取木桌上的橙红色玩具果实", True, (
        at("fruit", "orange_toy_fruit", "orange", .62, -.09, size=(.040, .035, .027)),
        at("cup", "turquoise_cup", "cyan", .53, .13),
        at("pot", "metal_pot", "steel", .75, .10, size=(.072, 0, .045)),
        at("bottle", "white_bottle", "white", .54, -.24, size=(.024, 0, .076)),
        at("fruit", "purple_ball", "purple", .85, .03, size=(.028, .028, .025)),
        at("bowl", "orange_bowl", "orange", .87, -.22, size=(.057, 0, .039)),
        at("panel", "cardboard_backdrop", "cardboard", 1.02, .02, size=(.012, .33, .13)))),
    86: ("round", "在白色圆桌上操作银色烤面包机", False, (
        at("lever_toaster", "silver_toaster", "steel", .61, .075, size=SIZES["toaster"], yaw=-.30),
        at("bowl", "red_bowl", "red", .75, -.15, size=(.075, 0, .040)),
        at("cup", "red_cup", "red", .89, .070, size=(.035, 0, .056)),
        at("cloth", "checkered_cloth", "blue", .88, .21, size=(.090, .065, .011), yaw=.15))),
    87: ("white", "操作白色台面上的透明多层收纳盒", True, (
        at("drawer_organizer", "transparent_organizer", "glass", .74, .075, size=(.085, .097, .22)),
        at("fruit", "orange_object", "orange", .81, -.22, size=(.043, .035, .034)),
        at("packet", "purple_packet", "purple", .62, -.25, size=(.053, .028, .006)),
        at("block", "blue_box", "blue", .47, .20, size=(.036, .037, .033)),
        at("panel", "whiteboard", "white", 1.085, .06, .20, size=(.013, .33, .20)))),
    88: ("stove", "在黑色灶台上搬动透明锅盖", True, (
        at("pot", "large_pot", "black", .83, .20, size=(.107, 0, .098)),
        at("lid", "clear_pot_lid", "glass", .83, .20, .109, size=(.104, 0, .009)),
        at("pot", "small_pot", "black", .55, -.19, size=(.071, 0, .055)),
        at("block", "yellow_handle", "yellow", .42, .22, size=(.045, .012, .012), yaw=.45))),
    89: ("white", "从盒内拿出一只小白瓶并放在桌面", True, (
        at("paper", "purple_mat", "purple", .65, .025, size=(.12, .14, .0015)),
        at("box", "clear_bottle_holder", "glass", .65, .025, .004, size=(.066, .060, .042)),
        at("bottle", "target_small_bottle", "white", .63, -.005, .012, size=(.013, 0, .055)),
        at("bottle", "small_bottle_2", "white", .675, .040, .012, size=(.013, 0, .055)),
        at("bottle", "small_bottle_3", "white", .62, .060, .012, size=(.012, 0, .048)),
        at("can", "black_appliance", "black", .92, .17, size=(.061, 0, .165)),
        at("block", "power_strip", "white", .84, -.21, size=(.096, .025, .015), yaw=.4))),
    90: ("wood", "把白布放入黑色方筐", True, (
        at("box", "black_basket", "black", .72, .10, size=(.080, .073, .12), yaw=.22),
        at("flex_cloth", "white_towel", "white", .56, -.18, size=(.092, .076, .013)),
        at("tape", "tape_roll", "gray", .81, -.21, size=(.036, 0, .024)),
        at("block", "green_tool", "green", .92, -.22, size=(.039, .014, .013), yaw=.51))),
    92: ("wood", "把金属锅移到桌子的左上角", True, (
        at("pot", "metal_pot", "steel", .59, .035, size=(.092, 0, .060)),
        at("fruit", "yellow_fruit", "yellow", .72, -.18, size=(.043, .026, .023)),
        at("cup", "yellow_cup", "yellow", .79, .015, size=(.033, 0, .062)),
        at("tray", "orange_container", "orange", .87, -.17, size=(.063, .044, .047), yaw=-.17),
        at("panel", "cardboard_backdrop", "cardboard", 1.01, .01, size=(.011, .31, .12)))),
    93: ("sink", "把出水管转到水槽中央", False, (
        at("bin", "blue_bin", "blue", .41, .56, -.73, size=(.13, .11, .61)),
        at("bottle", "blue_detergent", "blue", .79, -.20, size=(.031, 0, .177)),
        at("bottle", "white_detergent", "white", .92, -.23, size=(.054, 0, .20)),
        at("fruit", "brown_round_object", "wood", .52, -.17, size=(.021, .021, .020)),
        at("cloth", "orange_cloth", "orange", 1.015, -.33, size=(.061, .055, .008)))),
    94: ("floor", "拉开白色冰箱的上层冷冻室门", True, (
        at("fridge", "refrigerator", "white", .80, .05, -.73, size=(.20, .213, 1.24)),
        at("panel", "stove_side", "steel", .84, -.345, -.73, size=(.19, .145, .38)))),
    95: ("wood", "把散落的白色字母方块移成一排", False, (
        at("bowl", "translucent_bowl", "glass", .66, .22, size=(.132, 0, .074)),
        at("block", "letter_tile_a", "white", .56, -.08, size=(.011, .011, .003), yaw=.17),
        at("block", "letter_tile_c", "white", .63, -.10, size=(.011, .011, .003), yaw=-.19),
        at("block", "letter_tile_e", "white", .61, -.025, size=(.011, .011, .003), yaw=.79),
        at("block", "letter_tile_f", "white", .52, -.16, size=(.011, .011, .003), yaw=-.50),
        at("block", "letter_tile_i", "white", .66, -.17, size=(.011, .011, .003), yaw=.23),
        at("block", "letter_tile_r", "white", .61, -.22, size=(.011, .011, .003), yaw=.53),
        at("packet", "black_case", "black", .42, .155, size=(.074, .023, .008), yaw=-.17))),
    96: ("round", "把红色马克笔从白色圆桌放进无色透明杯", True, (
        at("pen", "red_marker", "red", .55, -.125, size=(.058, .0065, 0), yaw=.43),
        at("cup", "colorless_cup", "glass", .67, .070, size=(.043, 0, .095)))),
    97: ("stove", "把灶台上的两瓶调料移到旁边台面，再把锅内厨具移到灶台", True, (
        at("bottle", "red_seasoning_bottle", "red", .54, .225, size=(.031, 0, .107)),
        at("bottle", "white_seasoning_bottle", "white", .68, .246, size=(.026, 0, .093)),
        at("pot", "black_cooking_pot", "black", .67, -.12, size=(.094, 0, .080)),
        at("spoon", "wood_spatula", "wood", .665, -.12, .010, size=(.058, .006, 0), yaw=1.0),
        at("bowl", "small_counter_dish", "white", .86, -.28, size=(.068, 0, .030)),
        at("panel", "stove_backsplash", "gray", 1.09, -.005, .11, size=(.012, .40, .17)))),
    98: ("wood", "把黑碗里的彩色积木取出放到木桌上", False, (
        at("bowl", "black_bowl", "black", .65, .06, size=(.090, 0, .047)),
        at("block", "yellow_cube", "yellow", .63, .047, .010, size=(.018, .017, .017)),
        at("block", "teal_cube", "cyan", .676, .043, .010, size=(.018, .017, .017), yaw=.17),
        at("block", "orange_cube", "orange", .65, .091, .010, size=(.018, .017, .017), yaw=-.13),
        at("block", "red_cube", "red", .602, .082, .010, size=(.016, .015, .018), yaw=.28),
        at("packet", "yellow_tape_tab", "yellow", .42, .32, size=(.023, .010, .002)))),
    99: ("round_wood", "在靠窗木圆桌上操作彩色小物与餐具", False, (
        at("bowl", "blue_bowl", "blue", .78, .17, size=(.092, 0, .051)),
        at("bowl", "yellow_bowl", "yellow", .61, .09, size=(.070, 0, .044)),
        at("mug", "white_mug", "white", .44, -.235),
        at("cup", "tall_white_cup", "white", .75, -.20, size=(.038, 0, .10)),
        at("box", "cardboard_holder", "cardboard", .89, .015, size=(.078, .059, .037)),
        at("paper", "white_napkin", "white", .48, .19, size=(.064, .052, .002), yaw=.31),
        at("disc", "blue_piece", "cyan", .52, -.027, size=(.013, 0, .008)),
        at("disc", "green_piece", "green", .485, -.015, size=(.013, 0, .008)),
        at("disc", "pink_piece", "pink", .474, -.044, size=(.011, 0, .008)),
        at("scoop_spoon", "long_spoon", "steel", .55, -.085, size=(.075,.006,0), yaw=.35),
        *tuple(at("grain", f"colored_grain_{i}", ("purple","red","green")[i % 3],
                  .578 + .012 * (i % 6), .067 + .012 * (i // 6), .010,
                  size=(.0035,0,0)) for i in range(24)))),
}
