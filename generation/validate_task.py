"""由调度器独立运行 MuJoCo、参考策略和无动作对照。"""

import argparse
import copy
import importlib
import json
from pathlib import Path
import sys


def validate(task):
    import mujoco
    import numpy as np

    manifest = json.loads((task / "task.json").read_text(encoding="utf-8"))
    instruction = manifest.get("instruction")
    if not isinstance(instruction, str) or not instruction.strip():
        raise ValueError("task.json 必须包含非空 instruction")
    steps = manifest.get("steps")
    if type(steps) is not int or not 1 <= steps <= 20_000:
        raise ValueError("steps 必须是 1 到 20000 的整数")

    # 隔离模式下显式开放当前项目及任务包，以便复用已有模型和场景。
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.path.insert(0, str(task.parent))
    scene = importlib.import_module(f"{task.name}.scene")
    policy = importlib.import_module(f"{task.name}.policy")
    verifier = importlib.import_module(f"{task.name}.verifier")

    def success(model, data):
        verdict = verifier.is_success(model, data)
        if not isinstance(verdict, (bool, np.bool_)):
            raise TypeError("is_success 必须返回布尔值")
        return bool(verdict)

    def rollout(use_policy):
        model, data = scene.load_scene()
        if not isinstance(model, mujoco.MjModel) or not isinstance(data, mujoco.MjData):
            raise TypeError("load_scene 必须返回原生 MjModel 和 MjData")
        if not model.nu or data.time != 0:
            raise ValueError("场景必须在 t=0 重置并提供执行器")
        mujoco.mj_forward(model, data)
        if success(model, data):
            raise ValueError("验证器错误接受了重置后未执行任务的场景")

        initial_time = data.time
        if use_policy:
            # 策略只接触模型副本和观测副本，仿真推进由评测进程负责。
            act = policy.make_policy(copy.copy(model))
        limited = np.asarray(model.actuator_ctrllimited, dtype=bool)
        lower, upper = model.actuator_ctrlrange[limited].T
        for _ in range(steps):
            if use_policy:
                observation = {
                    name: getattr(data, name).copy()
                    for name in ("qpos", "qvel", "ctrl", "xpos", "xquat", "site_xpos", "site_xmat")
                }
                observation["time"] = float(data.time)
                control = np.asarray(act(observation), dtype=float)
                if control.shape != (model.nu,) or not np.isfinite(control).all():
                    raise ValueError("策略必须返回与执行器数量匹配的有限控制向量")
                if (control[limited] < lower).any() or (control[limited] > upper).any():
                    raise ValueError("参考策略输出超出了执行器限位")
                data.ctrl[:] = control
            mujoco.mj_step(model, data)
        if not np.isclose(data.time, initial_time + steps * model.opt.timestep):
            raise ValueError("仿真时间推进异常")
        if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all():
            raise ValueError("仿真状态含非有限值")
        mujoco.mj_forward(model, data)
        return success(model, data)

    if rollout(use_policy=False):
        raise ValueError("验证器错误接受了保持初始执行器指令的对照")
    if not rollout(use_policy=True):
        raise ValueError("实际执行参考策略后未通过任务验证")
    return {"reset_rejected": True, "passive_rejected": True, "reference_passed": True,
            "steps": steps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.task.resolve()), ensure_ascii=False))


if __name__ == "__main__":
    main()
