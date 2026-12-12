"""Harbor entry point for the Panda Lift Simulation Server."""

import os
from pathlib import Path

from simulation.panda_server import create_app

app = create_app(
    seed=int(os.environ.get("PANDA_SCENE_SEED", "42")),
    result_path=Path(os.environ.get("SIM_RESULT_PATH", "/state/result.json")),
)
