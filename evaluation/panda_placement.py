"""判分仅读取可信仿真容器中的物理状态。"""

import json
from pathlib import Path

import numpy as np

GOAL_XY = np.array([0.12, 0.0])
SETTLED_STEPS = 12


class PlacementVerifier:
    def __init__(self, env, result_path: Path, seed):
        self.env = env
        self.path = result_path
        self.seed = seed
        self.body = env.cube.root_body
        self.body_id = env.sim.model.body_name2id(self.body)
        start_pos = env.sim.data.body_xpos[self.body_id]
        self.start_xy = start_pos[:2].tolist()
        self.start_z = float(start_pos[2])
        self.ever_held = False
        self.held = False
        self.on_table = True
        self.lifted_while_held = False
        self.settled_steps = 0
        self.distance_xy = None
        self.write_result(finished=False, steps=0)

    def inspect_step(self):
        env = self.env
        data = env.sim.data
        pos = data.body_xpos[self.body_id]
        held = env._check_grasp(env.robots[0].gripper, env.cube)
        self.held = bool(held)
        self.ever_held |= self.held
        self.lifted_while_held |= bool(held and pos[2] - self.start_z >= 0.10)
        self.distance_xy = float(np.linalg.norm(pos[:2] - GOAL_XY))
        on_table = abs(pos[2] - (env.table_offset[2] + env.cube.size[2])) <= 0.008
        self.on_table = bool(on_table)
        still = (
            np.linalg.norm(data.get_body_xvelp(self.body)) <= 0.015
            and np.linalg.norm(data.get_body_xvelr(self.body)) <= 0.3
        )
        placed = self.lifted_while_held and not held and self.distance_xy <= 0.03 and on_table and still
        self.settled_steps = self.settled_steps + 1 if placed else 0

    def write_result(self, *, finished, steps, trajectory=None):
        evidence = {
            "seed": self.seed,
            "initial_cube_xy_m": self.start_xy,
            "finished": finished,
            "success": finished and self.settled_steps >= SETTLED_STEPS,
            "actions": steps,
            "ever_held": self.ever_held,
            "held_at_end": self.held,
            "on_table_at_end": self.on_table,
            "lifted_while_held": self.lifted_while_held,
            "distance_xy_m": self.distance_xy,
            "settled_steps": self.settled_steps,
        }
        if evidence["success"]:
            evidence["trajectory_candidate"] = trajectory
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(evidence, allow_nan=False) + "\n")
        temporary.replace(self.path)
