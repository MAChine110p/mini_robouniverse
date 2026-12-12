# Mini RoboUniverse

用 MuJoCo 搭建一个小型机器人操作实验项目。LLM 读取任务和环境观测，通过 Robot Harness 调用机器人技能。独立验证器根据仿真状态判断任务是否完成，交互轨迹可用于监督微调（SFT）和后续强化学习（RL）。

**当前进度。** Robosuite Panda Lift 仿真提供机器人状态观测、末端移动、夹爪控制、闭环抓取和桌面定点放置。抓取任务已接入 Harness 和独立判定。

## 目录结构

```text
mini_robouniverse/
├── main.py                  # 本地任务入口
├── harness.py               # 技能调用与任务判定
├── agent/                   # 模型、工具与交互循环
├── skills/                  # 观测、抓取、移动和放置
├── simulation/              # MuJoCo 环境、控制器与仿真服务
├── model/droid/             # DROID 场景 XML 与纹理
├── generation/              # 从演示生成场景与任务
├── evaluation/              # 批量评测、验证器与参考策略
├── training/
│   ├── align_atif.py        # ATIF 与仿真轨迹对齐
│   ├── train_sft.py         # 导出对话式 SFT 数据
│   └── train_rl.py          # RL 模块占位
├── datasets/
│   ├── droid_100/           # DROID Harbor 任务定义
│   └── _droid_runtime/      # DROID Harbor 共享运行时
├── harbor_tasks/            # 独立的 Panda 抓放与仿真健康检查任务
├── data/
│   ├── datasets/            # DROID 原始演示数据及说明
│   ├── raw/                 # 其他原始数据预留目录
│   ├── rollouts/            # 本地仿真轨迹
│   ├── sft/                 # 导出的训练样本
│   └── qa/                  # 仿真质检的图片、录像和对照数据
├── jobs/                    # Harbor 批次的配置、轨迹、判分与日志
├── docs/                    # 项目导读与评测报告
├── logs/                    # 本地诊断日志
├── tests/                   # 仓库测试
└── docker-compose.yaml      # DROID 仿真与 Agent 容器配置
```

项目背景见[机器人学习中文导读](docs/end_of_robot_learning_中文导读.md)。DROID 的验收记录见[逐场景评测](docs/evaluation/droid_results.md)和[固定判零任务复查](docs/evaluation/droid_blocker_repairs.md)。

## 运行抓取和放置测试

使用装有 robosuite、MuJoCo 和 NumPy 的项目环境，从仓库根目录运行。

```bash
# 无窗口运行 3 次抓取
MUJOCO_GL=egl .venv/bin/python main.py --headless --trials 3

# 随机重置 50 次，输出成功率和各阶段失败次数
MUJOCO_GL=egl .venv/bin/python -m tests.test_pick

# 批量测试抓取和桌面定点放置
MUJOCO_GL=egl .venv/bin/python -m tests.test_place_batch --trials 50 --seed 42
```

## 启动 MuJoCo Simulation Server

在已有 MuJoCo、Robosuite、NumPy 和 SciPy 的项目环境中安装 HTTP 服务依赖，从仓库根目录启动一个场景。

```bash
uv pip install --python .venv/bin/python fastapi==0.115.12 uvicorn==0.34.2 Pillow

# DROID 第 5 段，对应 Harbor 任务 droid_006
.venv/bin/python -m simulation.server droid --episode 5

# 另一个终端启动 Panda Lift，使用独立端口
.venv/bin/python -m simulation.server panda --seed 42 --port 8001
```

本地入口默认用 EGL 无窗口渲染，并监听 `127.0.0.1:8000`。每个进程持有一局仿真，请求在同一线程执行，物理时间由控制请求推进。重开一局时重启进程。Harbor 的 `simulation` 容器使用同一套服务实现。

| HTTP 接口 | 作用 |
| --- | --- |
| `GET /health` | 确认场景和渲染器已就绪 |
| `GET /describe` | 获取场景的控制频率、相机和动作预算 |
| `GET /observe` | 获取本体观测和 Base64 PNG，指定 `?camera=none` 时仅返回本体观测 |
| `POST /step` | 执行一个七维动作，JSON 请求体为数组，每项范围为 `[-1, 1]` |
| `POST /step_chunk` | Panda 专用，执行 1–32 个动作，JSON 请求体为二维数组 |
| `POST /move_pose`、`/grip`、`/wait` | DROID 专用，分别接收含 `position`、`close`、`seconds` 的 JSON 对象 |
| `POST /finish` | 提交当前局，冻结控制并写入判分结果 |

```bash
curl -fsS 'http://127.0.0.1:8000/observe?camera=none'
curl -fsS http://127.0.0.1:8000/step \
  -H 'Content-Type: application/json' -d '[0,0,0,0,0,0,0]'
curl -fsS -X POST http://127.0.0.1:8000/finish
```

判分由服务进程读取仿真状态后执行。结果 JSON 路径会在启动时打印，也可用 `--result` 指定一个新文件。DROID 可复用 [Python 客户端](datasets/_droid_runtime/robot_api.py)，Panda 可复用 [Python 客户端](harbor_tasks/pick-place-cube/environment/client/robot_api.py)，用 `ROBOT_API_URL` 指定服务地址。

仿真端在一局内记录初始观测和每次控制推进，提交 `/finish` 时将记录写入结果 JSON。`actions[i]` 把 `observations[i]` 推进到 `observations[i+1]`。`requests` 将控制请求映射到半开区间 `[start, end)`，并记录主动请求的相机 PNG 和对应观测索引。

- **DROID** 在 `trajectory` 中保留命令及命令级观测，在 `trajectory.control` 中记录更细的控制阶段。每个控制动作包含实际执行的 MuJoCo 执行器目标 `ctrl` 和持续的积分步数 `physics_steps`。一次 `move_pose` 可对应多个控制阶段。
- **Panda** 逐个记录 `step_chunk` 内的七维动作。仿真判分成功后生成 `trajectory_candidate`，由 Harbor 独立验证器验收并导出 `success-trajectory.json`。

## 批量采集模型执行的 Panda Lift 轨迹

配置模型 API 后，从仓库根目录运行：

```bash
MUJOCO_GL=egl .venv/bin/python -m agent.loop --llm --trials 10 --seed 42 --output-dir data/rollouts
```

`--trials` 指尝试次数，场景种子依次递增。每轮重置 Panda Lift 并从新的模型对话开始。通过抓取验证的轮次写入独立 JSON，默认目录为 `data/rollouts`。

`samples[0]` 是重置后的初始观测，`action` 为 `null`。从第 1 帧开始，每帧记录上一帧观测之后执行的 7 维控制指令，以及执行后的关节、末端、夹爪和方块状态。训练时可用 `samples[i-1]` 的观测配对 `samples[i].action`。

## 并行采集 Harbor 轨迹

准备 Docker Compose、Harbor 及模型凭据后，从仓库根目录运行。下面为 [DROID Harbor 数据集](datasets/droid_100/README.md)中两个指定任务各运行一次，同时最多运行两个试验。

```bash
python -m evaluation.harbor_batch run datasets/droid_100 \
  -i droid_006 -i droid_007 -a codex -m openai/gpt-6.2-sol -n 2 -k 1
```

每个试验使用独立的仿真与验证环境。`-n` 控制并发数，`-k` 控制每个任务的试验次数，重复试验沿用任务定义的初态。省略 `-i` 会运行整个数据集。命令启动时打印批次路径，默认位于 `jobs/harbor-batch`。

批次结束后自动生成 `collection/summary.json` 和 `collection/success.sft.jsonl`。只有已完成、无试验异常且 Harbor 独立验证奖励为 1 的试验通过筛选。报告记录每个试验的筛选结果、通过验证的仿真产物路径以及 ATIF 导出状态。SFT 文件每行对应一条可转换的成功 ATIF，图片路径指向原试验目录。零条可用轨迹时，输出为空文件。

已有批次也可以重新筛选。

```bash
python -m evaluation.harbor_batch collect jobs/harbor-droid/2026-12-10__23-36-27
```

## 对齐 Harbor ATIF 与仿真轨迹

DROID 和 Panda 的 Harbor 客户端会将响应头 `X-Simulation-Request-ID` 汇总为 `SIM_REQUEST_RANGE`，在 Python 进程退出时写到 stderr。一次工具结果可以关联多条仿真请求。采集时给 `harbor run` 加上 `--extra-instruction-path datasets/_droid_runtime/trace-instructions.md`，让 Agent 把回执保留在 ATIF 工具结果里。在 Harbor 容器外使用 Python 客户端时，可设置 `ROBOT_TRACE_REQUESTS=1` 启用回执。

采集结束后，从相同初态启动一个新的回放服务。以下以 `droid_006`（episode 5）为例，第二条命令在另一个终端执行，`TRIAL` 指向 Harbor 的单个试验目录。

```bash
MUJOCO_GL=osmesa .venv/bin/python -B -m simulation.server droid --episode 5 \
  --port 8001 --result /tmp/droid-replay.json

python -B -m training.align_atif "$TRIAL" --replay-url http://127.0.0.1:8001 \
  --replay-result /tmp/droid-replay.json -o "$TRIAL/alignment.json"
```

导出要求独立验证器奖励为 1，且所有仿真请求均可追溯至 ATIF 的 `step_id` 和 `tool_call_id`。回放会核对全部控制动作、本体观测、观测请求的 PNG 以及最终判分证据。严格复验应使用采集时的仿真镜像和渲染环境。对齐文件保留各请求的动作半开区间和观测索引。ATIF 图像以 SHA-256 匹配源观测，若多个请求的图像完全相同，保留所有候选请求 ID。缺少请求 ID 的历史轨迹需重新采集才能完成精确对齐。

## 单独转换 Harbor ATIF 轨迹

收齐 DROID 成功轨迹并生成逐步回放报告后，可传入一个或多个 Harbor 批次目录，汇总为一个 SFT 文件。

```bash
python -m training.train_sft jobs/harbor-droid --require-alignment --drop-codex-context \
  -o data/sft/droid_verified_replay.jsonl
```

启用 `--require-alignment` 后，转换器在每个试验目录查找 `alignment.json`，核对 ATIF、仿真产物与报告中记录的图片 SHA-256，并在 `metadata.alignment_path` 写入报告路径。没有报告的轨迹会跳过。如果报告与原始产物不一致，命令会报错并保留已有数据集。也可在 `python -m evaluation.harbor_batch collect` 命令加上同一个参数，逐条记录缺少报告或产物校验失败的原因。使用 `--output-dir` 可以将这一轮的筛选结果写入单独目录。

转换器仅使用 Python 标准库，读取试验的 `agent/trajectory.json`。DROID 原始演示和仿真动作日志需经过各自的数据处理流程。

输入可为单个 ATIF JSON 或包含 `trajectory.json` 的目录，支持多个输入。默认只导出 Harbor 独立验证器奖励为 1 的轨迹，奖励来自试验目录中的 `verifier/reward.txt` 或 `verifier/reward.json` 的 `reward` 字段。转换单独保存的 ATIF 文件时，可加 `--all-trajectories`，一并接受未判分和失败轨迹。

每行是一个完整的多轮样本。`messages` 保留任务、助手回复、工具调用及对应结果，`tools` 在 ATIF 提供工具定义时写出，`metadata` 记录原始轨迹与奖励。工具参数保留为 JSON 对象，媒体保留为本地绝对路径或 URL。上例的 `--drop-codex-context` 会清除 Codex 首条任务前的运行环境提示。只有文本模型时，加 `--text-only` 可跳过含媒体的轨迹，并将正文输出为字符串。

导出的工具仍对应采集时的接口，例如 DROID Harbor 轨迹里的 Codex `exec`。训练端需要选择支持对应工具和媒体格式的聊天模板，并配置只对助手回复与调用计算损失。[Harbor ATIF 格式](https://docs.harborframework.com/agents/atif)

## 从 DROID 100 视频搭建的 Panda 场景

场景参考本地 `data/datasets/droid_100` 各段的两路外部相机和一路腕部相机。用首帧还原道具摆放，用中段和末帧核对操作对象与目标。场景尺寸、道具位姿和外部机位由视频估计，腕部相机沿用第 0 段的安装估计。机械臂采用 Robosuite 的 Franka Panda 和 Robotiq 2F-85 模型，首帧构型由记录的末端位姿求逆运动学得到。[DROID 硬件说明](https://droid-dataset.github.io/droid/hardware-setup/shopping-list.html)

| Episode   | 原始指令                                | 场景文件与交互物体                                                                     |
| --------- | --------------------------------------- | -------------------------------------------------------------------------------------- |
| 0（默认） | Put the marker in the pot               | [木桌、马克笔和空心锅](model/droid/marker_in_pot.xml)                                   |
| 60        | Put the green block in the bowl         | [木桌、自由积木和带独立底面的空心碗](model/droid/green_block_in_bowl.xml)               |
| 66        | Put the orange toy into the wooden box  | [橙色玩具和盖板固定在半开位置的空心木盒](model/droid/orange_toy_in_wooden_box.xml)      |
| 74        | Move the yellow mug forward             | [白桌和带把手的自由杯体](model/droid/yellow_mug_forward.xml)                            |
| 77        | Close the drawer                        | [白色台面、键盘和带滑动关节的抽屉](model/droid/close_drawer.xml)，初始打开 28.5 厘米    |
| 91        | Put the yellow cube inside the blue cup | [黄色目标方块、绿色干扰方块和可移动的空心蓝杯](model/droid/yellow_cube_in_blue_cup.xml) |

```bash
# 打开桌面窗口，或切换到视频对应机位
.venv/bin/python -m simulation.droid_scene
.venv/bin/python -m simulation.droid_scene --episode 60
.venv/bin/python -m simulation.droid_scene --episode 74 --view exterior_image_1_left
.venv/bin/python -m simulation.droid_scene --episode 77 --view exterior_image_2_left
.venv/bin/python -m simulation.droid_scene --list

# 无窗口步进并导出四路初始画面
MUJOCO_GL=egl .venv/bin/python -m simulation.droid_scene --episode 77 --headless --snapshot-dir /tmp/droid_77
```

场景支持多视角查看、关节位置控制和道具接触仿真。下面的任务环境通过物理控制执行参考策略。视频轨迹回放仍待接入。

其余 94 段已按本地 DROID 视频复建为简化布局，编号 0–99 均能从同一入口加载。[布局数据](simulation/droid_video_layouts.py) 记录每段的道具、初始位置和操作说明，其中 54 段的操作说明来自画面推断。木桌、圆桌、灶台和水槽等使用共享几何，杯碗保留底面和内腔，部分门、龙头和按键带关节。道具尺寸和相机位置为估计值，布料、软袋和液体涉及的操作只复建初始态及刚体接触。

```bash
# 预览第 21 段（橡皮鸭入锅）或第 94 段（打开冷冻室门）
.venv/bin/python -m simulation.droid_scene --episode 21
MUJOCO_GL=egl .venv/bin/python -m simulation.droid_scene --episode 94 --headless --snapshot-dir /tmp/droid_94
```

### DROID 任务环境与验收

`DroidEnvironment(episode)` 加载现有场景。宿主可以调用 `reset(seed=17)` 做可复现的随机初始化，调用 `observe()` 读取机器人状态，调用 `step(action)` 推进 20 毫秒。七维动作依次是世界坐标系的三维平移增量、三维旋转向量增量与夹爪指令，各项取值范围是 `[-1, 1]`。夹爪指令负值张开、零保持、正值闭合。随机初态在标称布局附近扰动机器人关节和自由道具的平面位置。

宿主可调用 `evaluation.droid_tasks.run_droid_episode`，将自然语言指令和工具白名单交给 Agent 适配器，再单独运行 Ground Truth 验证器。Agent 可读机器人自身状态和相机画面，可通过 `action` 或复用的 `move_to` 运动技能控制 Panda。工件位姿真值、接触、道具关节状态、参考策略及验证结果保留在宿主。

独立进程中的 Agent 可以启动以下 JSON Lines 工具服务。第一行返回任务指令和工具签名。之后每行发送形如 `{"name":"observe","arguments":{}}` 的请求并读取一行结果。相机响应包含 JPEG 的 Base64 数据。

```bash
MUJOCO_GL=egl .venv/bin/python -B -m agent.droid_tools --episode 91 --seed 17
```

```bash
.venv/bin/python -B -m unittest -v tests.test_droid_tasks tests.test_droid_verifier tests.test_droid_special_verifier tests.test_harness
.venv/bin/python -B -m evaluation.droid_benchmark --episode 91
OPENBLAS_NUM_THREADS=1 .venv/bin/python -B -m evaluation.droid_benchmark --jobs 4 --output docs/evaluation/droid_results.md
```

[逐场景的测试结果](docs/evaluation/droid_results.md)记录默认初态、两种随机初态、四秒无动作对照和重置检查。指定自然语言中缺失的目标、刚体几何无法表达的动作，以及当前策略的控制失败均在对应场景下列出。

任务验收同时检查轨迹与终态。宿主逐物理步记录深穿入，并拒绝在积分之外被改写的位姿、速度或时间。[录像与仿真对照](data/qa/README.md)记录几处曾出现假通过的场景及修复后的复验。

## DROID 场景批量生成

调度器从 `data/datasets/droid_100` 逐段读取 DROID 演示，提取各机位的起始、中间和结束帧，同时提供原始机器人状态。每条演示使用独立的临时工作区调用 `codex exec`。外层验证器负责加载和重置 MuJoCo 场景、用执行器控制向量推进参考策略，以及检查重置状态和无动作对照均未达到目标。

需要已登录的 Codex CLI、FFmpeg 和安装了 PyArrow 的调度 Python。仿真默认使用原有的 `.venv/bin/python`，也可以用 `--sim-python` 指定另一套 MuJoCo 环境。

从 GitHub 克隆后，运行场景批量生成前，需要从 [Hugging Face 的 DROID-100 数据集](https://huggingface.co/datasets/lerobot/droid_100/tree/main/videos)下载原始视频。已生成的场景和 Harbor 任务可直接使用。

```bash
hf download lerobot/droid_100 --repo-type dataset --include 'videos/**' \
  --local-dir data/datasets/droid_100
```

```bash
# 本机 lerobot 环境已安装 PyArrow。先预览首批任务，不调用 Codex。
/home/lex/miniconda3/envs/lerobot/bin/python -B generation/generate_task.py --dry-run

# 单实例处理最多五条待生成演示。
HTTPS_PROXY=http://127.0.0.1:7897 HTTP_PROXY=http://127.0.0.1:7897 MUJOCO_GL=egl \
  /home/lex/miniconda3/envs/lerobot/bin/python -B generation/generate_task.py --limit 5

# 指定 episode 0，并允许重新处理此前重试耗尽的任务。
HTTPS_PROXY=http://127.0.0.1:7897 HTTP_PROXY=http://127.0.0.1:7897 MUJOCO_GL=egl \
  /home/lex/miniconda3/envs/lerobot/bin/python -B generation/generate_task.py --episode 0 --retry-failed
```

生成命令中的代理是本机配置，调度器会继承当前终端的代理环境变量。

通过独立验证的任务保存到 `tasks/droid_000000/` 这类目录，包含任务说明、场景、策略、判分器和 `validation.json`。每次尝试的 Codex 事件、已报告的 token 用量和验证输出位于 `tasks/.generation/`。重复运行会继续处理未完成的演示并跳过已有产物。生成和评测默认分别限时 1800 秒和 120 秒，每条演示最多尝试两次。可用 `--timeout`、`--verify-timeout` 和 `--attempts` 调整。

在 Ubuntu 上可用 `tmux new -s real2sim` 启动会话，执行上述命令后用 `Ctrl+B` 再按 `D` 离开，返回时运行 `tmux attach -t real2sim`。

## 用 LLM 抓取方块

使用 DeepSeek 时，先在 [DeepSeek 开放平台](https://platform.deepseek.com/api_keys) 创建 API Key，然后在仓库根目录运行。终端输入密钥时不会回显。

```bash
.venv/bin/python -m pip install openai
read -rsp 'DeepSeek API key: ' DEEPSEEK_API_KEY
export DEEPSEEK_API_KEY
echo
LLM_MODEL=deepseek-flash MUJOCO_GL=egl .venv/bin/python -m agent.loop --llm
```

### 使用 OpenAI

从仓库根目录运行。`LLM_MODEL` 填你的 OpenAI API 项目可用且支持工具调用的模型 ID。

```bash
.venv/bin/python -m pip install openai
read -rsp 'OpenAI API key: ' OPENAI_API_KEY
export OPENAI_API_KEY
echo
export LLM_MODEL='你的模型 ID'
MUJOCO_GL=egl .venv/bin/python -m agent.loop --llm
```

### Harness 与 Verifier

| 调用方   | 接口与权限                                                                                        |
| -------- | ------------------------------------------------------------------------------------------------- |
| Agent    | 通过 `observe` 读取关节位置、末端位置和夹爪开口，通过 `pick` 或 `place(x, y, z)` 调用技能。 |
| Harness  | 持有当前环境，读取技能定位所需的数据并执行动作。工具只返回公开观测或执行结果。                    |
| Verifier | 从同一环境直接读取方块高度和夹爪接触。抓取任务结束后，终端会单独显示 Verifier 判定。              |

加上 `--render` 可打开仿真窗口。直接运行 `.venv/bin/python -m agent.loop` 会启动无需密钥的模拟演示。

也可通过 MCP stdio 启动 Harness。MCP 同时开放 `move_to`、`open_gripper` 和 `close_gripper` 三个技能。

```bash
.venv/bin/python -m pip install mcp
MUJOCO_GL=egl .venv/bin/python harness.py
```

## 第一个任务

将桌面上的红色方块放入盒子。当前脚本已支持搬运到桌面目标位置。计划加入盒子和成功判定，再让 LLM 执行完整任务。

1. Agent 调用 `describe()` 了解动作格式与步数预算，调用 `observe()` 获取图像和关节状态。
2. Agent 根据观测生成控制程序。程序调用逆运动学和轨迹生成逻辑，再通过 `step_chunk()` 执行一段动作。
3. Agent 重新观测，按需调整动作，最后调用 `finish()`。
4. 验证器检查方块是否已放入盒子，录制模块保存本轮交互和最终结果。

上述接口是入盒任务的规划。当前 Panda Lift 的 `observe()` 返回机器人自身状态，方块真实坐标由技能和评测代码在仿真内部使用。

## 实现顺序

- [ ] 搭建 MuJoCo 场景，用脚本跑通抓取、放置与成功判定。
- [ ] 接入 Harness 和 LLM，记录完整交互轨迹。
- [ ] 在不同初始摆放下评测任务成功率和执行步数。
- [ ] 用成功轨迹尝试小模型 LoRA 微调，再探索基于验证器奖励的强化学习。

## 获取代码

```bash
git clone https://github.com/MAChine110p/mini_robouniverse.git
cd mini_robouniverse
```

本仓库目前为私有，克隆需要有访问权限的 GitHub 账号。
