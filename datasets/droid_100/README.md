# DROID 100 Harbor Dataset

本地数据集包含 `droid_001` 至 `droid_100`。任务编号从 1 开始，`task.toml` 的 `metadata.episode` 从 0 开始。例如 `droid_001` 对应 episode 0（马克笔入锅），`droid_100` 对应 episode 99。每个任务使用原 DROID 场景的默认初态。

从项目根目录运行，需安装支持 Compose 侧车产物和独立验证环境的 Harbor（实测版本 0.28.0）及 Docker Compose。

```bash
# 单场景的参考策略试验
harbor run -p datasets/droid_100/droid_001 -a oracle -n 1

# 整个 Dataset 的参考策略试验
harbor run -p datasets/droid_100 -a oracle -n 2

# 用 Codex 评估指定场景，需要对应模型凭据
harbor run -p datasets/droid_100 -i droid_001 -a codex -m openai/gpt-6.2-sol -n 1
```

每个任务目录包括 `instruction.md`、`task.toml`、`environment/`、`solution/` 和 `tests/`。构建会使用仓库内的 [共享运行时](../_droid_runtime/)、仿真代码与模型，请在完整仓库中运行。

Agent 容器通过 `robot_api` 观察场景、驱动机械臂和提交结果。MuJoCo 侧车执行 [轨迹完整性及终态判分](../../evaluation/droid_tasks.py)，通过 Harbor 向独立验证容器交付 `simulation-result.json`。只有已提交且仿真端接受的试验得到奖励 1。产物中的 `trajectory` 保存控制命令及执行前后的本体观测。Oracle 通过相同的公开接口重放参考策略，不读取已生成的预期分数来判定成功。

默认初态下，现有参考策略通过 59/100 个场景，56 个场景在默认初态及随机种子 17、43 下均通过。仍有 4 个任务因演示证据不足而保留固定判零标记。其余任务按仿真轨迹和终态评分。逐场景的失败原因和修复情况见 [DROID 实测报告](../../docs/evaluation/droid_results.md)与[固定判零任务复查](../../docs/evaluation/droid_blocker_repairs.md)。

更新源场景、指令或参考策略后，从项目根目录重新生成对应任务文件：

```bash
PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1 NUMBA_DISABLE_JIT=1 \
  .venv/bin/python datasets/_droid_runtime/generate.py --jobs 4
```

可以用 `--episode 0` 只更新 `droid_001`。
