"""Generate local Harbor tasks and nominal reference plans from the DROID registry."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from evaluation.droid_tasks import instruction, run_oracle, verify
from simulation.droid_environment import DroidEnvironment
from simulation.droid_scene import EPISODES


DATASET = Path(__file__).resolve().parents[1] / "droid_100"

TASK = """schema_version = "1.4"

[[artifacts]]
source = "/state/result.json"
destination = "simulation-result.json"
service = "simulation"

[metadata]
episode = {episode}

[agent]
timeout_sec = 420

[verifier]
environment_mode = "separate"
timeout_sec = 30

[verifier.env]
DROID_EXPECTED_EPISODE = "{episode}"

[environment]
build_timeout_sec = 600
"""

COMPOSE = """services:
  main:
    build:
      context: ../../../_droid_runtime
      dockerfile: agent.Dockerfile
      args:
        PYTHON_IMAGE: ${{HARBOR_SMOKE_PYTHON_IMAGE:-python:3.12-slim}}
        NODE_IMAGE: ${{HARBOR_SMOKE_NODE_IMAGE:-node:22.23.5-bookworm-slim}}
    environment:
      ROBOT_API_URL: http://simulation:8000
    networks: [default, robot]
    depends_on:
      simulation:
        condition: service_healthy

  simulation:
    build:
      context: ../../../_droid_runtime
      dockerfile: simulation.Dockerfile
      args:
        PYTHON_IMAGE: ${{HARBOR_SMOKE_PYTHON_IMAGE:-python:3.12-slim}}
      additional_contexts:
        project_simulation: ../../../../simulation
        project_evaluation: ../../../../evaluation
        project_models: ../../../../model/droid
    environment:
      DROID_EPISODE: "{episode}"
    networks: [robot]
    cap_drop: [ALL]
    security_opt: [no-new-privileges:true]
    healthcheck:
      test: [CMD, python, -c, "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]
      interval: 2s
      timeout: 3s
      retries: 45

networks:
  robot:
    internal: true
"""

CONTROLS = """
使用工作目录中的 Python 模块 `robot_api` 操作 Franka Panda。每局有 75 秒仿真时间。

- `describe()` 返回场景编号、相机名和控制频率。
- `observe()` 返回外部视角 PNG 和本体状态。用 `save_image(observation, "/tmp/view.png")` 保存画面，或用 `observe("none")` 仅读取本体状态。
- `step(action)` 以 50 Hz 执行七维动作 `[dx, dy, dz, rx, ry, rz, grip]`。每项属于 `[-1, 1]`，平移比例为 0.03 米，旋转比例为 0.12 弧度，均在世界坐标系。夹爪负值张开、零保持、正值闭合。
- `move_pose(position, rotation=None)` 驱动末端到世界坐标中的目标，单位为米。可选姿态是 3×3 旋转矩阵，省略则保持当前腕部姿态。返回观测与是否到达目标。
- `grip(close)` 开合夹爪。`wait(seconds)` 推进仿真并保持控制目标，每次最多 5 秒。
- 完成后调用 `finish()` 提交并冻结仿真。评分依据仿真轨迹和终态。
"""

SOLVE = """#!/bin/sh
set -eu
exec python /app/replay.py /solution/plan.jsonl
"""

TEST = """#!/bin/sh
set -eu
mkdir -p /logs/verifier
python - <<'GRADE'
import json
import os
from pathlib import Path

result = json.loads(Path("/state/result.json").read_text(encoding="utf-8"))
if result["episode"] != int(os.environ["DROID_EXPECTED_EPISODE"]):
    raise RuntimeError("Simulation artifact belongs to a different episode")
passed = result["finished"] is True and result["success"] is True
Path("/logs/verifier/reward.txt").write_text(f"{int(passed)}\\n")
print(result.get("reason", "Trial was not submitted"))
GRADE
"""

VERIFIER_DOCKERFILE = """ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE}
COPY test.sh /tests/test.sh
"""

VERIFIER_COMPOSE = """services:
  main:
    build:
      context: .
      args:
        PYTHON_IMAGE: ${HARBOR_SMOKE_PYTHON_IMAGE:-python:3.12-slim}
"""


class Recorder:
    """Record the physical control calls that a reference policy makes."""

    def __init__(self, environment):
        self.env = environment
        self.commands = []

    def __getattr__(self, name):
        return getattr(self.env, name)

    def record(self, operation, **parameters):
        self.commands.append({"operation": operation, "parameters": parameters})

    def move_pose(self, position, rotation=None, *, tolerance=0.006, max_steps=160):
        self.record("move_pose", position=list(map(float, position)),
                    rotation=None if rotation is None else [list(map(float, row)) for row in rotation],
                    tolerance=float(tolerance), max_steps=int(max_steps))
        return self.env.move_pose(position, rotation, tolerance=tolerance, max_steps=max_steps)

    def grip(self, close, *, position=None):
        self.record("grip", close=bool(close), position=None if position is None else float(position))
        return self.env.grip(close, position=position)

    def wait(self, seconds):
        self.record("wait", seconds=float(seconds))
        return self.env.wait(seconds)


def record_plan(episode):
    environment = DroidEnvironment(episode)
    try:
        recorder = Recorder(environment)
        try:
            stage = run_oracle(recorder)
        except RuntimeError:
            if not environment.integrity_failure:
                raise
            stage = "invalid_physics"
        passed, reason = verify(environment)
        metadata = {"episode": episode, "stage": stage, "passed": bool(passed), "reason": reason}
        plan = "\n".join(json.dumps(item, ensure_ascii=False, allow_nan=False)
                         for item in [metadata, *recorder.commands])
        return episode, bool(passed), plan + "\n"
    finally:
        environment.close()


def write_task_file(episode, relative, content):
    path = DATASET / f"droid_{episode + 1:03d}" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    if path.suffix == ".sh":
        path.chmod(0o755)


def write_task(episode):
    write_task_file(episode, "task.toml", TASK.format(episode=episode))
    write_task_file(episode, "instruction.md", f"# DROID {episode + 1:03d}\n\n{instruction(episode)}\n" + CONTROLS)
    write_task_file(episode, "environment/docker-compose.yaml", COMPOSE.format(episode=episode))
    write_task_file(episode, "solution/solve.sh", SOLVE)
    write_task_file(episode, "tests/test.sh", TEST)
    write_task_file(episode, "tests/Dockerfile", VERIFIER_DOCKERFILE)
    write_task_file(episode, "tests/docker-compose.yaml", VERIFIER_COMPOSE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=int, choices=EPISODES, action="append")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    episodes = args.episode or EPISODES
    for episode in episodes:
        write_task(episode)
    passed_count = 0
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context("spawn")) as pool:
        for episode, passed, plan in pool.map(record_plan, episodes):
            write_task_file(episode, "solution/plan.jsonl", plan)
            passed_count += passed
    print(f"Generated {len(episodes)} tasks. Nominal reference passes: {passed_count}.")


if __name__ == "__main__":
    main()
