"""Isolated MuJoCo service for a single Harbor trial."""

import base64
import json
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from PIL import Image
from pydantic import BaseModel, Field

from evaluation.droid_tasks import verify
from simulation.droid_environment import ACTION_PERIOD, DroidEnvironment
from simulation.droid_scene import CAMERAS
from simulation.trajectory import TrajectoryRecorder


Scalar = Annotated[float, Field(strict=True, allow_inf_nan=False)]
Component = Annotated[Scalar, Field(ge=-1, le=1)]
CommandAction = Annotated[list[Component], Field(min_length=7, max_length=7)]
Vector = Annotated[list[Scalar], Field(min_length=3, max_length=3)]


class Pose(BaseModel):
    position: Vector
    rotation: tuple[Vector, Vector, Vector] | None = None
    tolerance: Annotated[Scalar, Field(gt=0, le=0.03)] = 0.006
    max_steps: Annotated[int, Field(strict=True, ge=1, le=250)] = 160


class Grip(BaseModel):
    close: bool
    position: Annotated[Scalar, Field(ge=0, le=0.8)] | None = None


class Wait(BaseModel):
    seconds: Annotated[Scalar, Field(gt=0, le=5)]


class Trial:
    def __init__(self, env, result_path):
        self.env = env
        self.result_path = result_path
        self.result = {"episode": env.episode, "finished": False, "success": False}
        initial = env.observe()
        self.trajectory = {"observations": [initial], "commands": []}
        self.recorder = TrajectoryRecorder(initial)
        env.control_observer = self.recorder.record_step
        self.write_result(self.result)

    def write_result(self, result):
        temporary = self.result_path.with_name(self.result_path.name + ".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False))
        temporary.replace(self.result_path)

    def apply(self, operation, parameters, http_response):
        if self.result["finished"] or self.env.done:
            raise HTTPException(409, "Trial finished or simulation time exhausted")
        start = len(self.recorder.actions)
        completed = False
        failure = False
        try:
            response = getattr(self.env, operation)(**parameters)
            completed = True
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        except RuntimeError:
            if not self.env.integrity_failure:
                raise
            response = False
            failure = True
        finally:
            if completed or failure or len(self.recorder.actions) > start:
                observation = self.env.observe()
                if failure:
                    observation["done"] = True
                commands = self.trajectory["commands"]
                request_id = self.recorder.record_control(
                    operation, start, command=len(commands), interrupted=not completed,
                )
                http_response.headers["X-Simulation-Request-ID"] = request_id
                commands.append({"operation": operation, "parameters": parameters})
                self.trajectory["observations"].append(observation)
        if failure:
            self.finish()
        return {"observation": observation, "reached": response} if operation == "move_pose" else observation

    def finish(self, response=None):
        if not self.result["finished"]:
            success, reason = verify(self.env)
            request_id = self.recorder.record_finish() if response is not None else None
            result = {
                "episode": self.env.episode,
                "finished": True,
                "success": bool(success and self.trajectory["commands"]),
                "reason": reason if self.trajectory["commands"] else "No commands executed",
                "trajectory": {**self.trajectory, "control": self.recorder.payload()},
            }
            try:
                self.write_result(result)
            except Exception:
                if request_id is not None:
                    self.recorder.requests.pop()
                raise
            self.result = result
            if request_id is not None:
                response.headers["X-Simulation-Request-ID"] = request_id
        return {"finished": True}


def create_app(*, episode: int, result_path: Path) -> FastAPI:
    """Serve one episode and write its verification evidence to result_path."""
    @asynccontextmanager
    async def lifespan(app):
        env = DroidEnvironment(episode)
        try:
            trial = Trial(env, result_path)
            trial.env.camera()
            app.state.trial = trial
            yield
        finally:
            env.close()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.include_router(router)
    return app


router = APIRouter()


async def invalid_request(request, error):
    return JSONResponse({"detail": "Invalid control command"}, status_code=422)


# A single event loop serializes state changes and rendering on the GL thread.
@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/describe")
async def describe(request: Request):
    env = request.app.state.trial.env
    return {
        "episode": env.episode,
        "cameras": list(CAMERAS),
        "action_hz": 1 / ACTION_PERIOD,
        "horizon_seconds": env.horizon,
    }


@router.get("/observe")
async def observe(request: Request, response: Response, camera: str = "overview"):
    if camera != "none" and camera not in CAMERAS:
        raise HTTPException(422, "Unknown camera")
    trial = request.app.state.trial
    observation = trial.env.observe()
    if camera != "none":
        image = BytesIO()
        Image.fromarray(trial.env.camera(camera)).save(image, format="PNG")
        observation.update(camera=camera, rgb_png_base64=base64.b64encode(image.getvalue()).decode("ascii"))
    if not trial.result["finished"]:
        response.headers["X-Simulation-Request-ID"] = trial.recorder.record_observe(
            camera, observation.get("rgb_png_base64"),
        )
    return observation


@router.post("/step")
async def step(request: Request, response: Response, action: CommandAction):
    return request.app.state.trial.apply("step", {"action": action}, response)


@router.post("/move_pose")
async def move_pose(request: Request, response: Response, command: Pose):
    return request.app.state.trial.apply("move_pose", command.model_dump(), response)


@router.post("/grip")
async def grip(request: Request, response: Response, command: Grip):
    return request.app.state.trial.apply("grip", command.model_dump(), response)


@router.post("/wait")
async def wait(request: Request, response: Response, command: Wait):
    return request.app.state.trial.apply("wait", command.model_dump(), response)


@router.post("/finish")
async def finish(request: Request, response: Response):
    return request.app.state.trial.finish(response)
