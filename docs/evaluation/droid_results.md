# DROID MuJoCo 任务实测

共检查 100 个场景。默认初态下 59 个 oracle 通过，在默认初态和全部指定种子下均通过的场景有 56 个。
各随机种子通过数为 17 有 58 个，43 有 57 个。
随机初态使用种子 17, 43。每个种子对 Panda 七关节和自由道具的平面位置施加小幅扰动。
无动作检查要求保持初始控制指令前进 4 秒，无物理异常且终态判分拒绝成功。复位检查要求动作和 oracle 执行前后恢复同一初态。随机检查要求种子可复现且初态未达成任务。
Oracle 通过需要全程物理轨迹和终态均合格。接触穿入达到 12 mm，或达到 5 mm 并持续 20 ms，以及积分之外位姿、速度或时间被改写，均会驳回。

| Episode | 任务 | 复位 | 无动作对照 | 随机检查 | 默认 oracle | 种子 17 | 种子 43 | 失败阶段及验证原因 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 00 | 把桌上的马克笔放进锅里。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 01 | 把糖果条放到第一层架子的左侧 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 candy_bar:carry / candy_bar 仍与夹指接触 |
| 02 | 把一包绿色小袋放进灰碗 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17 green_sachet:carry / 6.490s 穿模 10.1 mm（world#4 / green_sachet#34）；43 green_sachet:carry / 6.491s 穿模 10.1 mm（world#4 / green_sachet#34） |
| 03 | 把蓝色薯片袋放进水槽 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 chips:grasp / 14.678s 穿模 6.2 mm（world#4 / chips#19）；17 chips:grasp / 8.849s 穿模 6.4 mm（world#4 / chips#19）；43 chips:grasp / 10.082s 穿模 5.0 mm（world#4 / chips#19） |
| 04 | 把杯里的笔放到桌面 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 sharpie:carry / 5.233s 穿模 6.9 mm（teal_mug#32 / sharpie#37）；17 sharpie:carry / 5.149s 穿模 5.3 mm（sharpie#37 / gripper0_left_inner_knuckle_collision）；43 sharpie:carry / 5.229s 穿模 7.0 mm（teal_mug#32 / sharpie#37） |
| 05 | 把绿色方块移到黑碗旁的桌面。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 06 | 把碗里的笔取出放到白色圆桌 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 07 | 用短橙红件接触长橙红件后松开。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 08 | 把红色把手移到蓝色台钳的近侧。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 09 | 把黄色方盒放进白色纸盒。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 10 | 把平底锅向右移动 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 11 | 把透明玻璃杯放进洗碗机的第二排。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 12 | 拿起透明锅盖并盖到黑锅 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 13 | 把条纹毛巾上的黑色物体移到右侧白纸 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 14 | 抓取台面一侧的深色软物 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 gray_cloth:lost_grasp / gray_cloth 抬升 0.000 米，X 位移 0.047 米，接触夹指 0 侧；17/43 gray_cloth:lost_grasp / gray_cloth 抬升 0.000 米，X 位移 0.048 米，接触夹指 0 侧 |
| 15 | 将灶台旁的透明容器放到橱柜内，与调料瓶同层。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 16 | 把小蓝瓶从白色台面上拿起，放到白色浅托盘内。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 17 | 把格纹布拉过小桌桌面 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 plaid_blanket:slide_approach / plaid_blanket 沿目标方向移动 0.000 米，横向偏差 0.000 米 |
| 18 | 抓取灰蓝布料并移向木桌 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17 slid / 3.778s 穿模 10.9 mm（world#4 / blue_cloth#9）；43 slid / 3.777s 穿模 10.9 mm（world#4 / blue_cloth#9） |
| 19 | 把黄色玩具零件放进绿色圆形玩具的凹槽。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 20 | 把黑色盖板从底座上滑开并留在桌面。 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 slid / black_lid 距桌面目标 0.186 米，桌面支撑=False |
| 21 | 把橙色橡皮鸭放进金属锅 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 22 | 用黑色板擦擦白板 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 23 | 关闭左侧墙面开关 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 24 | 把台面纸巾移到垃圾桶 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 tissues:lost_grasp / 4.191s 穿模 12.1 mm（world#4 / tissues#9）；17 tissues:lost_grasp / 4.271s 穿模 12.1 mm（world#4 / tissues#9）；43 tissues:lost_grasp / 4.270s 穿模 12.0 mm（world#4 / tissues#9） |
| 25 | 将中间的叉子放进白色沥水架中部 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 middle_fork:grasp / middle_fork 未落稳在 white_rack 的目标内腔，局部位置 [-0.25, -0.129, 0.009]；17 middle_fork:grasp / middle_fork 未落稳在 white_rack 的目标内腔，局部位置 [-0.235, -0.129, -0.001]；43 middle_fork:grasp / middle_fork 未落稳在 white_rack 的目标内腔，局部位置 [-0.238, -0.13, -0.001] |
| 26 | 把黑色电线放进储物盒 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/43 released / 3.779s 穿模 11.2 mm（world#4 / cable#9）；17 released / 3.780s 穿模 11.4 mm（world#4 / cable#9） |
| 27 | 把面包插入银色烤面包机 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 28 | 把白书放在纸巾盒上 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 white_book:lost_grasp / white_book 未在 tissue_box 的指定位置获得向上支撑，横向偏差 0.289 米；17 white_book:lost_grasp / white_book 未在 tissue_box 的指定位置获得向上支撑，横向偏差 0.286 米；43 white_book:lost_grasp / white_book 未在 tissue_box 的指定位置获得向上支撑，横向偏差 0.291 米 |
| 29 | 把亮黄色圆柱积木搬到积木堆旁的空处，放下并松开。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 30 | 把米色部件从蓝色玩具水槽里取出，放在水槽近侧的圆桌上。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 31 | 夹起木质小圆桌上的白色扁盒，再放回桌面。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 32 | 把长条包装移向水槽旁的白碗 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 striped_package:carry / 6.566s 穿模 6.5 mm（striped_package#19 / white_bowl#35）；17 striped_package:carry / 6.569s 穿模 6.5 mm（striped_package#19 / white_bowl#35）；43 striped_package:carry / 6.567s 穿模 6.5 mm（striped_package#19 / white_bowl#35） |
| 33 | 把蓝色方块上的深灰方块移到粉色方块上。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 34 | 把蓝色凡士林罐移近镜面 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 35 | 把灰色毛巾放到右边的瓶子上 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 gray_towel:lost_grasp / gray_towel 未在 target_bottle 的指定位置获得向上支撑，横向偏差 0.192 米；17 gray_towel:lost_grasp / gray_towel 未在 target_bottle 的指定位置获得向上支撑，横向偏差 0.189 米；43 gray_towel:lost_grasp / gray_towel 未在 target_bottle 的指定位置获得向上支撑，横向偏差 0.193 米 |
| 36 | 在圆桌上拾取白色薄片 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 white_sheet:grasp / 3.909s 穿模 5.3 mm（world#4 / white_sheet#6）；17 white_sheet:grasp / white_sheet 抬升 0.000 米，X 位移 0.015 米，接触夹指 0 侧；43 white_sheet:grasp / white_sheet 抬升 0.000 米，X 位移 0.017 米，接触夹指 0 侧 |
| 37 | 夹取白色台面上的纸巾 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 white_tissue:lost_grasp / white_tissue 抬升 0.000 米，X 位移 0.036 米，接触夹指 0 侧 |
| 38 | 拉动床上的蓝色布料 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 blue_towel:slide_precontact / blue_towel 沿目标方向移动 0.000 米，横向偏差 0.000 米 |
| 39 | 取出左侧白盒里的两件折叠白布 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 folded_cloth_2:lost_grasp / 3.953s 穿模 6.4 mm（folded_cloth_1#14 / folded_cloth_2#15）；17 folded_cloth_2:lost_grasp / 3.924s 穿模 5.8 mm（folded_cloth_1#14 / folded_cloth_2#15）；43 folded_cloth_2:lost_grasp / 4.004s 穿模 5.8 mm（folded_cloth_1#14 / folded_cloth_2#15） |
| 40 | 把桌上的物品放进纸箱 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 orange_object:carry / 19.124s 穿模 12.4 mm（world#4 / orange_object#16）；17 orange_object:carry / 18.783s 穿模 6.2 mm（cardboard_box#10 / orange_object#16）；43 orange_object:carry / 18.931s 穿模 12.1 mm（world#4 / orange_object#16） |
| 41 | 操作纸杯旁的黑色马克笔，松开后留在桌面。 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 unsupported / 实拍末段马克笔仍在桌面，需确认中间操作和有效终点。 |
| 42 | 在靠垫上重新摆正黑色遥控器，使它转动后留在同一靠垫上。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 43 | 把棕色折片移过透明杯上方，再放在透明杯后侧、绿色小物旁的桌面。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 44 | 将木托盘里的绿色方块取出并放到圆桌空处。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 45 | 在金属碗和浅盒附近抓起蓝色圆片。 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 blue_disc:lost_grasp / 4.419s 穿模 8.0 mm（world#4 / blue_disc#39）；17 blue_disc:lost_grasp / 4.417s 穿模 8.8 mm（world#4 / blue_disc#39）；43 blue_disc:lost_grasp / 4.497s 穿模 8.9 mm（world#4 / blue_disc#39） |
| 46 | 把白色瓶子直立放在黑色小家电顶面。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 47 | 转动装有蓝色笔状物的透明包装，使包装和蓝件都留在桌上，蓝件保留在包装内。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 48 | 拿起红柄工具，拨动红碗旁的一组黑色散粒，再放下工具。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 49 | 移动桌上的小型透明容器 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 50 | 把桌上的浅色毛巾放进黑盒 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17 pale_towel:cloth_grasp / 3.721s 柔性物体穿入 5.5 mm；43 pale_towel:cloth_grasp / 3.720s 柔性物体穿入 5.5 mm |
| 51 | 在蓝布和绿色布旁抓取金属小锅 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 52 | 开关水龙头，再把勺子放进沥水架 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 53 | 把电脑鼠标放进微波炉 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 mouse:carry / 4.246s 穿模 5.5 mm（world#4 / mouse#6） |
| 54 | 把荧光色马克笔放进蓝绿色杯子 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 highlighter:orient_marker / highlighter 仍与夹指接触 |
| 55 | 在白圆桌上抓取带红色印记的白色软物 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 white_soft_item:lost_grasp / 3.791s 穿模 5.7 mm（world#4 / white_soft_item#6）；17 white_soft_item:lost_grasp / 3.793s 穿模 5.5 mm（world#4 / white_soft_item#6）；43 white_soft_item:lost_grasp / 3.800s 穿模 5.3 mm（world#4 / white_soft_item#6） |
| 56 | 将白毛巾和黄毛巾放进筐，马克笔和胶带放进杯 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 white_towel:lost_grasp / 10.173s 穿模 10.1 mm（world#4 / white_towel#14）；17 white_towel:lost_grasp / 10.250s 穿模 10.2 mm（world#4 / white_towel#14）；43 white_towel:lost_grasp / 10.172s 穿模 10.1 mm（world#4 / white_towel#14） |
| 57 | 按下黑色键盘上的一个按键 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 58 | 将蓝杯与粉杯套放，然后松开夹爪。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 59 | 按一下浅色盒旁红色面板的圆钮，然后撤开夹爪。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 60 | 把绿色方块放进碗里。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 61 | 在纸箱旁抓取透明塑料件 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 clear_plastic:lost_grasp / 3.528s 穿模 7.0 mm（world#4 / clear_plastic#14）；17/43 clear_plastic:grasp / 3.528s 穿模 7.0 mm（world#4 / clear_plastic#14） |
| 62 | 在开口纸盒里抓取带粉色封口的透明袋 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 clear_zip_bag:grasp / clear_zip_bag 抬升 0.000 米，X 位移 -0.019 米，接触夹指 0 侧；17 clear_zip_bag:grasp / clear_zip_bag 抬升 -0.000 米，X 位移 -0.015 米，接触夹指 0 侧；43 clear_zip_bag:descend / clear_zip_bag 抬升 0.004 米，X 位移 0.023 米，接触夹指 1 侧 |
| 63 | 在木台面上转动黑色遥控器，然后松开，保持遥控器平放。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 64 | 抓起蓝色漏斗并朝机械臂方向搬运。演示的释放位置不可见，提交时保持夹持。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 65 | 抓住木勺柄，将木勺从灶台移到靠机械臂的一侧。提交时保持夹持。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 66 | 把橙色玩具放进半开的木盒里。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 67 | 拉开玩具厨房里银色微波炉的门。 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 toy_microwave_door_joint:joint_approach / toy_microwave_door_joint 位移或角度为 0.000，目标 -0.800 ± 0.200 |
| 68 | 取下较小黑锅上的透明盖子并放在圆桌空处。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 69 | 把拉出的小桌上的橙色物件移到电脑桌 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 70 | 把绿色毛绒玩具向左移动 | 通过 | 通过 | 通过 | 通过 | 失败 | 失败 | 17 released / green_plush 沿目标方向移动 -0.038 米，横向偏差 0.059 米；43 released / green_plush 尚未静置 |
| 71 | 把右侧白衣物移到左边，再把蓝白衣物叠到左侧衣堆上 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 right_white_cloth:descend / 7.090s 柔性物体穿入 5.7 mm |
| 72 | 把黄色杯放进红碗，再把红碗放到黑色小家电顶面。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 73 | 把黄色香蕉形物件从水果托盘移到圆桌 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 74 | 把黄色马克杯沿桌面朝机械臂方向移动约 20 厘米，保持杯身直立。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 75 | 把透明杯移到右边 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 76 | 操作木桌上透明袋内的深色物件 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 unsupported / 场景把透明软袋近似为开口浅盘，封口及袋内操作终点均未定义。 |
| 77 | 把打开的抽屉推到完全关上。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 78 | 在木台面上抓取小食品罐 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 79 | 在白色台面和深色杯内操作长柄匙 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 unsupported / 演示只有 13 帧，画面没有显示长柄匙受到操作。 |
| 80 | 把台面上的多件包装连续放进打开的木抽屉。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 81 | 把龙头出水管从右侧转到中央，再打开龙头 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 82 | 翻开大纸箱盖，再把盖子翻回。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 83 | 在白桌上操作绿色圆形玩具与彩色零件 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 unsupported / 演示在绿色玩具被抓取的中途结束，未显示结果。 |
| 84 | 在黑色圆桌上捡起餐叉，移向白色餐具盒 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 released / 10.723s 穿模 9.0 mm（world#4 / loose_fork#11）；17 released / 10.715s 穿模 5.2 mm（loose_fork#11 / loose_spoon#15）；43 released / 10.723s 穿模 8.7 mm（world#4 / loose_fork#11） |
| 85 | 把木桌上的橙红色玩具果实移向机械臂一些，放回桌面并松开。 | 通过 | 通过 | 通过 | 通过 | 失败 | 通过 | 17 released / orange_toy_fruit 沿目标方向移动 0.087 米，横向偏差 0.214 米 |
| 86 | 压下银色烤面包机的拉杆，然后撤开夹爪。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 87 | 拉开透明多层收纳盒的中层抽屉，松开后保留开启状态。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 88 | 把透明锅盖从大锅上取下并放到灶台空处。 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 clear_pot_lid:carry / clear_pot_lid 距桌面目标 0.095 米，桌面支撑=False；17 clear_pot_lid:approach / clear_pot_lid 距桌面目标 0.251 米，桌面支撑=False；43 clear_pot_lid:carry / clear_pot_lid 距桌面目标 0.100 米，桌面支撑=False |
| 89 | 从盒内拿出一只小白瓶并放在桌面 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 90 | 把白布放入黑色方筐 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 RuntimeError: MuJoCo physics time did not advance as requested |
| 91 | 把黄色方块放进蓝杯里。 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 92 | 把金属锅移到桌子的左上角 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 93 | 把出水管转到水槽中央 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 joint_executed / faucet_joint 位移或角度为 -0.480，目标 0.000 ± 0.100 |
| 94 | 拉开白色冰箱的上层冷冻室门 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认/17/43 refrigerator_upper_door_joint:door_approach / refrigerator_upper_door_joint 位移或角度为 0.000，目标 -0.950 ± 0.200 |
| 95 | 把散落的白色字母方块移成一排 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 letter_tile_a:carry / 7.124s 穿模 12.1 mm（world#4 / letter_tile_a#34）；17 letter_tile_a:carry / 6.892s 穿模 12.0 mm（world#4 / letter_tile_a#34）；43 letter_tile_a:carry / letter_tile_a 距桌面目标 0.033 米，桌面支撑=True；letter_tile_c 距桌面目标 0.124 米，桌面支撑=True；letter_tile_e 距桌面目标 0.099 米，桌面支撑=True；letter_tile_f 距桌面目标 0.176 米，桌面支撑=False；letter_tile_i 距桌面目标 0.274 米，桌面支撑=True；letter_tile_r 距桌面目标 0.340 米，桌面支撑=True |
| 96 | 把红色马克笔从白色圆桌放进无色透明杯 | 通过 | 通过 | 通过 | 失败 | 失败 | 失败 | 默认 red_marker:carry / 10.358s 穿模 5.9 mm（red_marker#6 / colorless_cup#11）；17 red_marker:carry / 10.319s 穿模 6.4 mm（red_marker#6 / colorless_cup#11）；43 red_marker:carry / 10.362s 穿模 6.0 mm（red_marker#6 / colorless_cup#11） |
| 97 | 把灶台上的两瓶调料移到旁边台面，再把锅内厨具移到灶台 | 通过 | 通过 | 通过 | 通过 | 通过 | 通过 |  |
| 98 | 把黑碗里的彩色积木取出放到木桌上 | 通过 | 通过 | 通过 | 失败 | 通过 | 失败 | 默认 yellow_cube:descend / yellow_cube 仍与夹指接触；teal_cube 仍与夹指接触；orange_cube 距桌面目标 0.234 米，桌面支撑=False；red_cube 距桌面目标 0.151 米，桌面支撑=False；43 yellow_cube:descend / 16.399s 穿模 5.6 mm（teal_cube#35 / gripper0_left_inner_finger_collision） |
| 99 | 拿起长匙拨动黄碗里的彩色散粒，把长匙从碗里取出并放下。演示未标注后续转移容器。 | 通过 | 通过 | 通过 | 通过 | 通过 | 失败 | 43 released / 12.407s 穿模 6.2 mm（yellow_bowl#45 / long_spoon_shaft） |
