"""Validate simulation evidence and publish only verified trajectories."""

import base64
import json
import math
from pathlib import Path

ACTION_BUDGET = 600
OBSERVATION_WIDTHS = {"eef_pos": 3, "eef_quat_xyzw": 4, "joint_pos": 7, "joint_vel": 7}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def vector(values, width):
    return isinstance(values, list) and len(values) == width and all(map(finite_number, values))


def verified_trajectory(result):
    if not (result.get("finished") is True and result.get("success") is True):
        return None
    count = result["actions"]
    distance = result["distance_xy_m"]
    settled = result["settled_steps"]
    require(type(count) is int and 1 <= count <= ACTION_BUDGET, "Invalid action count")
    require(result["lifted_while_held"] is True, "Cube was not lifted while held")
    require(finite_number(distance) and 0 <= distance <= 0.03, "Cube outside goal tolerance")
    require(type(settled) is int and 12 <= settled <= count, "Cube did not settle")

    trace = result["trajectory_candidate"]
    require(trace["schema_version"] == 1, "Unsupported trajectory schema")
    actions, observations = trace["actions"], trace["observations"]
    require(len(actions) == count and len(observations) == count + 1, "Unequal timeline lengths")
    for index, action in enumerate(actions):
        require(vector(action, 7) and all(-1 <= value <= 1 for value in action), f"Invalid action {index}")
    for index, obs in enumerate(observations):
        require(
            type(obs["actions"]) is int and obs["actions"] == index
            and type(obs["remaining_actions"]) is int
            and obs["remaining_actions"] == ACTION_BUDGET - index
            and obs["finished"] is False,
            f"Misaligned observation {index}",
        )
        for field, width in OBSERVATION_WIDTHS.items():
            require(vector(obs[field], width), f"Invalid {field} at observation {index}")
        require(finite_number(obs["gripper_width"]) and obs["gripper_width"] >= 0,
                f"Invalid gripper width at observation {index}")

    cursor = 0
    for index, request in enumerate(trace["requests"]):
        kind = request["type"]
        if kind == "finish":
            require(index == len(trace["requests"]) - 1 and request["at"] == cursor == count,
                    "Misplaced finish request")
        elif kind == "observe":
            require(type(request["at"]) is int and request["at"] == cursor, "Misplaced observation request")
            camera = request["camera"]
            require(camera in ("none", "birdview", "agentview"), "Invalid camera")
            if camera != "none":
                png = base64.b64decode(request["rgb_png_base64"], validate=True)
                require(png.startswith(b"\x89PNG\r\n\x1a\n"), "Invalid camera image")
        else:
            start, end = request["start"], request["end"]
            require(type(start) is int and type(end) is int and start == cursor and start < end <= count,
                    "Action request has a gap or overlap")
            require((kind == "step" and end - start == 1) or (kind == "step_chunk" and end - start <= 32),
                    "Invalid action request size")
            cursor = end
    require(cursor == count, "Incomplete action request coverage")

    return {**trace, "verification": {key: value for key, value in result.items()
                                      if key != "trajectory_candidate"}}


def main():
    output = Path("/logs/verifier")
    output.mkdir(parents=True, exist_ok=True)
    exported = output / "success-trajectory.json"
    exported.unlink(missing_ok=True)
    try:
        result = json.loads(Path("/state/result.json").read_text())
        trace = verified_trajectory(result)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        print(f"Rejected simulation evidence: {exc}")
        trace = None

    if trace is not None:
        temporary = exported.with_suffix(".tmp")
        temporary.write_text(json.dumps(trace, allow_nan=False) + "\n")
        temporary.replace(exported)
        print(f"Verified {len(trace['actions'])} actions and {len(trace['observations'])} observations.")
    (output / "reward.txt").write_text("1\n" if trace is not None else "0\n")


if __name__ == "__main__":
    main()
