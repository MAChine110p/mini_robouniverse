# Mini RoboUniverse

用 MuJoCo 搭建一个小型机器人操作实验项目。LLM 读取任务和环境观测，生成 Python 代码，通过 Robot Harness 控制机械臂。独立验证器根据仿真状态判断任务是否完成，交互轨迹可用于监督微调（SFT）和后续强化学习（RL）。

**当前进度**：九个 Python 模块已建立，现阶段仅包含模块说明。仿真、模型调用、评测和训练均待实现。

## 目录结构

| 文件 | 职责 |
| --- | --- |
| `env.py` | 加载 MuJoCo 场景，推进仿真，提供相机观测与关节状态。 |
| `harness.py` | 向 Agent 提供 `describe()`、`observe()`、`step()`、`step_chunk()` 和 `finish()`。 |
| `agent.py` | 管理消息上下文、调用 LLM、执行生成的代码并回传工具结果。 |
| `controller.py` | 求解逆运动学，生成关节轨迹和夹爪指令。 |
| `verifier.py` | 根据仿真状态判断任务是否成功，返回二元奖励。 |
| `rollout.py` | 记录任务、模型输出、工具调用、观测和最终结果。 |
| `train_sft.py` | 使用交互轨迹对学生模型进行监督微调。 |
| `train_rl.py` | 使用验证器提供的奖励进行后续强化学习。 |
| `evaluate.py` | 运行评测任务，汇总成功率和执行步数。 |

## 第一个任务

将桌面上的红色方块放入盒子。计划先用脚本控制器跑通抓取与放置，再接入 LLM。

1. Agent 调用 `describe()` 了解动作格式与步数预算，调用 `observe()` 获取图像和关节状态。
2. Agent 根据观测生成控制程序。程序调用逆运动学和轨迹生成逻辑，再通过 `step_chunk()` 执行一段动作。
3. Agent 重新观测，按需调整动作，最后调用 `finish()`。
4. 验证器检查方块是否已放入盒子，录制模块保存本轮交互和最终结果。

验证器可以读取仿真内部状态。Agent 通过 Harness 接收图像和关节状态，方块真实坐标仅供验证使用。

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
