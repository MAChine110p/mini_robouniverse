# DROID 100

拿起长匙拨动黄碗里的彩色散粒，把长匙从碗里取出并放下。演示未标注后续转移容器。

使用工作目录中的 Python 模块 `robot_api` 操作 Franka Panda。每局有 75 秒仿真时间。

- `describe()` 返回场景编号、相机名和控制频率。
- `observe()` 返回外部视角 PNG 和本体状态。用 `save_image(observation, "/tmp/view.png")` 保存画面，或用 `observe("none")` 仅读取本体状态。
- `step(action)` 以 50 Hz 执行七维动作 `[dx, dy, dz, rx, ry, rz, grip]`。每项属于 `[-1, 1]`，平移比例为 0.03 米，旋转比例为 0.12 弧度，均在世界坐标系。夹爪负值张开、零保持、正值闭合。
- `move_pose(position, rotation=None)` 驱动末端到世界坐标中的目标，单位为米。可选姿态是 3×3 旋转矩阵，省略则保持当前腕部姿态。返回观测与是否到达目标。
- `grip(close)` 开合夹爪。`wait(seconds)` 推进仿真并保持控制目标，每次最多 5 秒。
- 完成后调用 `finish()` 提交并冻结仿真。评分依据仿真轨迹和终态。
