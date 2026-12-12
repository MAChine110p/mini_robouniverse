"""Single-episode HTTP boundary for the project's Panda Lift scene."""

import base64
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import Annotated

import mujoco
import numpy as np
from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from PIL import Image
from pydantic import Field

from simulation.environment import make_lift_env
from evaluation.panda_placement import GOAL_XY, PlacementVerifier
from simulation.trajectory import TrajectoryRecorder

ACTION_BUDGET = 600
MAX_CHUNK = 32
IMAGE_SIZE = 384
OVERHEAD_Z = 1.65
OVERHEAD_XY = [0.05, 0.0]
OVERHEAD_FOV = 36
CUBE_TOP_Z = 0.842
Component = Annotated[float, Field(strict=True, ge=-1, le=1, allow_inf_nan=False)]
Action = Annotated[list[Component], Field(min_length=7, max_length=7)]
Chunk = Annotated[list[Action], Field(min_length=1, max_length=MAX_CHUNK)]


class Episode:
    def __init__(self, env, renderer, result_path, seed):
        self.env = env
        self.renderer = renderer
        self.steps = 0
        self.finished = False
        self.verifier = PlacementVerifier(env, result_path, seed)
        self.recorder = TrajectoryRecorder(self.state())

    def state(self):
        obs = self.env._get_observations(force_update=True)
        return {
            "actions": self.steps,
            "remaining_actions": ACTION_BUDGET - self.steps,
            "finished": self.finished,
            "eef_pos": obs["robot0_eef_pos"].tolist(),
            "eef_quat_xyzw": obs["robot0_eef_quat"].tolist(),
            "joint_pos": obs["robot0_joint_pos"].tolist(),
            "joint_vel": obs["robot0_joint_vel"].tolist(),
            "gripper_width": float(abs(np.diff(obs["robot0_gripper_qpos"])[0])),
        }

    def observe(self, camera, response):
        obs = {**self.recorder.observations[-1], "finished": self.finished}
        if camera != "none":
            self.renderer.update_scene(self.env.sim.data._data, camera=camera)
            image = BytesIO()
            Image.fromarray(self.renderer.render()).save(image, format="PNG")
            obs["camera"] = camera
            obs["rgb_png_base64"] = base64.b64encode(image.getvalue()).decode("ascii")
        if not self.finished:
            response.headers["X-Simulation-Request-ID"] = self.recorder.record_observe(
                camera, obs.get("rgb_png_base64"),
            )
        return obs

    def advance(self, actions, request_type, response):
        if self.finished or len(actions) > ACTION_BUDGET - self.steps:
            raise HTTPException(409, "Episode finished or insufficient action budget")
        start = self.steps
        try:
            for action in actions:
                self.env.step(np.asarray(action))
                self.steps += 1
                self.recorder.record_step(action, self.state())
                self.verifier.inspect_step()
        finally:
            if len(self.recorder.actions) > start:
                response.headers["X-Simulation-Request-ID"] = self.recorder.record_control(request_type, start)
        self.verifier.write_result(finished=False, steps=self.steps)
        return self.recorder.observations[-1]

    def finish(self, response):
        if not self.finished:
            request_id = self.recorder.record_finish()
            try:
                self.verifier.write_result(finished=True, steps=self.steps, trajectory=self.recorder.payload())
            except Exception:
                self.recorder.requests.pop()
                raise
            response.headers["X-Simulation-Request-ID"] = request_id
            self.finished = True
        return {"finished": True, "actions": self.steps}


def create_app(*, seed: int, result_path: Path) -> FastAPI:
    """Serve one episode and write its verification evidence to result_path."""
    @asynccontextmanager
    async def lifespan(app):
        env = make_lift_env(hard_reset=False, horizon=ACTION_BUDGET + 100, seed=seed)
        try:
            env.reset()
            for _ in range(20):
                env.step(np.array([0., 0., 0., 0., 0., 0., -1.]))
            model = env.sim.model._model
            camera_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "birdview")
            model.cam_pos[camera_id] = [*OVERHEAD_XY, OVERHEAD_Z]
            model.cam_fovy[camera_id] = OVERHEAD_FOV
            mujoco.mj_forward(model, env.sim.data._data)
            with mujoco.Renderer(model, height=IMAGE_SIZE, width=IMAGE_SIZE) as renderer:
                app.state.episode = Episode(env, renderer, result_path, seed)
                renderer.update_scene(env.sim.data._data, camera="birdview")
                renderer.render()
                yield
        finally:
            env.close()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.include_router(router)
    return app


router = APIRouter()


async def invalid_request(request, exc):
    # Avoid echoing an arbitrarily large body or non-JSON values such as NaN.
    return JSONResponse({"detail": "Invalid action, chunk or camera"}, status_code=422)


# Handlers run on the single event-loop thread. No simulation or GL call yields
# control mid-request, so actions, observations and finish use the same state.
@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/describe")
async def describe(request: Request):
    scale = 2 * (OVERHEAD_Z - CUBE_TOP_Z) * np.tan(np.deg2rad(OVERHEAD_FOV / 2)) / IMAGE_SIZE
    return {
        "robot": "Franka Panda",
        "controller": "OSC_POSE",
        "action_order": ["dx", "dy", "dz", "droll", "dpitch", "dyaw", "gripper"],
        "action_range": [-1, 1],
        "gripper": {"open": -1, "hold": 0, "close": 1},
        "control_hz": 20,
        "action_budget": ACTION_BUDGET,
        "max_chunk": MAX_CHUNK,
        "table_z_m": float(request.app.state.episode.env.table_offset[2]),
        "nominal_cube_center_z_m": 0.821,
        "goal_xy_m": GOAL_XY.tolist(),
        "cameras": ["birdview", "agentview"],
        "birdview": {
            "image_size_px": IMAGE_SIZE,
            "center_pixel": (IMAGE_SIZE - 1) / 2,
            "center_xy_m": OVERHEAD_XY,
            "meters_per_pixel_at_cube_top": float(scale),
            "axes": "world x increases with image row; world y increases with image column",
        },
    }


@router.get("/observe")
async def observe(request: Request, response: Response, camera: str = "birdview"):
    if camera not in ("birdview", "agentview", "none"):
        raise HTTPException(422, "Unknown camera")
    return request.app.state.episode.observe(camera, response)


@router.post("/step")
async def step(request: Request, response: Response, action: Action):
    return request.app.state.episode.advance([action], "step", response)


@router.post("/step_chunk")
async def step_chunk(request: Request, response: Response, actions: Chunk):
    return request.app.state.episode.advance(actions, "step_chunk", response)


@router.post("/finish")
async def finish(request: Request, response: Response):
    return request.app.state.episode.finish(response)
