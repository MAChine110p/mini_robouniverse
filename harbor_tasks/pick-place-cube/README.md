# Panda 方块抓放

任务复用项目的 `simulation/environment.py` 和 Robosuite Panda Lift。构建时只把环境工厂复制到 `simulation` 镜像，因此需要从完整仓库运行。每个试验启动一局，目标是桌面上的 `[0.12, 0.0]` 米。场景种子默认为 42，可在宿主机用 `PANDA_SCENE_SEED` 指定。每次 `harbor run` 使用同一个种子，评测多个随机初态时为每个种子单独启动一组试验。

| SDK 函数 | 返回或作用 |
| --- | --- |
| `describe()` | 动作顺序、控制频率、目标、相机和俯视投影标定 |
| `observe(camera="birdview")` | PNG 和末端、关节、夹爪观测，`camera="none"` 只读本体状态 |
| `step(action)` | 执行一个有限的七维归一化动作，返回执行后的本体状态 |
| `step_chunk(actions)` | 先校验整批，再依次执行 1–32 个动作，返回末帧本体状态 |
| `finish()` | 冻结当前试验，重复提交会返回同一确认 |

每局允许 600 个动作。完成提交或动作预算不足后，动作请求返回 HTTP 409。方块位置、接触信息和判分记录保留在 `simulation`。判分要求夹持方块升高至少 10 厘米，并在目标 3 厘米范围内释放且稳定 12 个控制步。Harbor 从 `simulation` 收集判分记录，再交给独立验证容器生成奖励。

轨迹从预热结束后的初始观测开始记录。每个 `actions[i]` 对应从 `observations[i]` 到 `observations[i + 1]`，其中包括 `step_chunk()` 中间的本体观测。`requests` 按顺序记录动作请求的半开区间 `[start, end)`，以及 Codex 主动调用 `observe()` 时使用的观测索引、相机和返回的 PNG。批次内的中间观测由服务端采集，Codex 在该次调用中只收到末帧。

从仓库根目录运行，需要支持 Compose 侧车产物和独立验证器的 Harbor 版本。

```bash
harbor run -p harbor_tasks/pick-place-cube -a oracle -n 1 -o jobs/harbor-robot
PANDA_SCENE_SEED=17 harbor run -p harbor_tasks/pick-place-cube -a codex -m openai/gpt-6.2-sol \
  --agent-kwarg version=0.172.0 -n 1 -o jobs/harbor-robot
```

Codex 可用 `OPENAI_API_KEY`，或加 `--agent-env CODEX_FORCE_AUTH_JSON=1` 使用本机登录。使用代理时，将 `simulation` 加入 `NO_PROXY`。可以通过 `HARBOR_SMOKE_PYTHON_IMAGE` 和 `HARBOR_SMOKE_NODE_IMAGE` 指定基础镜像。

试验目录内的 `artifacts/simulation-result.json` 是验证器的输入，记录实际种子、方块初始位置、最后一次动作请求后的判分进度和提交状态。仿真判定成功时会附带轨迹候选。独立验证器核对成功条件、动作与观测的维度和索引、以及请求对动作区间的覆盖。通过时它写出 `verifier/success-trajectory.json` 并给出奖励 1。
