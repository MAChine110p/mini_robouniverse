"""Run a local MuJoCo Simulation Server for a single trial."""

import argparse
import os
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--port", type=int, default=8000, help="Local HTTP port (default: 8000)")
    common.add_argument("--result", type=Path, help="Path to a new result JSON file")

    scenes = parser.add_subparsers(dest="scene", required=True)
    droid = scenes.add_parser("droid", parents=[common], help="Run a DROID scene")
    droid.add_argument("--episode", type=int, default=0, help="DROID episode number (default: 0)")
    panda = scenes.add_parser("panda", parents=[common], help="Run Panda Lift pick-and-place")
    panda.add_argument("--seed", type=int, default=42, help="Panda scene seed (default: 42)")
    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.result is not None and (args.result.exists() or args.result.is_symlink()):
        parser.error("--result must point to a new file")

    os.environ.setdefault("MUJOCO_GL", "egl")
    if args.scene == "droid":
        from .droid_scene import EPISODES
        from .droid_server import create_app

        if args.episode not in EPISODES:
            droid.error(f"unknown episode {args.episode}; expected {min(EPISODES)}–{max(EPISODES)}")
        scene_options = {"episode": args.episode}
    else:
        from .panda_server import create_app

        if args.seed < 0:
            panda.error("--seed must be non-negative")
        scene_options = {"seed": args.seed}

    import uvicorn

    result_path = args.result or Path(tempfile.mkdtemp(prefix="mujoco-")) / "result.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Simulation result will be written to {result_path.resolve()}", flush=True)
    uvicorn.run(create_app(result_path=result_path, **scene_options), host="127.0.0.1",
                port=args.port, workers=1)


if __name__ == "__main__":
    main()
