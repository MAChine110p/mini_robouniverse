import numpy as np
import robosuite as suite

from skills.grasp import pick
from skills.place import place


# 1. 创建仿真环境
env = suite.make(
    env_name="Lift",
    robots="Panda",
    has_renderer=True,
    has_offscreen_renderer=False,
    use_camera_obs=False,
)

try:
    # 2. 初始化环境
    obs = env.reset()

    # 3. 获取方块初始位置
    cube_pos = obs["cube_pos"].copy()

    # 4. 设置目标位置：沿 x 轴移动 10 cm
    target = cube_pos + np.array([0.1, 0, 0])

    # 5. 执行抓取技能
    result = pick(env, cube_pos)
    print("抓取结果：", result)

    assert result["success"], "抓取失败"

    # 6. 执行放置技能
    place(env, target)

    # 7. 获取方块最终位置
    obs = env._get_observations(force_update=True)
    final_pos = obs["cube_pos"]

    # 8. 计算放置误差
    error = np.linalg.norm(final_pos - target)

    print("初始位置：", cube_pos)
    print("目标位置：", target)
    print("最终位置：", final_pos)
    print("位置误差：", error)
    print("搬运成功：", error < 0.03)

finally:
    env.close()
