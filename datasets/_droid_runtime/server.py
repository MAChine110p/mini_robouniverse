"""Harbor entry point for the DROID Simulation Server."""

import os
from pathlib import Path

from simulation.droid_server import create_app

app = create_app(
    episode=int(os.environ["DROID_EPISODE"]),
    result_path=Path(os.environ.get("DROID_RESULT", "/state/result.json")),
)
