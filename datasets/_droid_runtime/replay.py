"""Replay a reference policy's public commands against the trial service."""

import json
import sys
from pathlib import Path

import robot_api


COMMANDS = {name: getattr(robot_api, name) for name in ("move_pose", "grip", "wait", "step")}


def main(path):
    with path.open(encoding="utf-8") as stream:
        metadata = json.loads(next(stream))
        if robot_api.describe()["episode"] != metadata["episode"]:
            raise RuntimeError("Reference plan and live scene disagree")
        for line in stream:
            command = json.loads(line)
            observation = COMMANDS[command["operation"]](**command["parameters"])
            if observation.get("observation", observation)["done"]:
                break
        robot_api.finish()
    print(metadata["stage"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
