"""Client for the public DROID control API."""

import atexit
import base64
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


_receipts = []


@atexit.register
def _report_receipts():
    ranges = []
    for request_id in _receipts:
        trace_id, index = request_id.split(":")
        index = int(index)
        if ranges and ranges[-1][0] == trace_id and ranges[-1][2] == index:
            ranges[-1][2] += 1
        else:
            ranges.append([trace_id, index, index + 1])
    for trace_id, start, end in ranges:
        print(f"SIM_REQUEST_RANGE={trace_id}:{start}-{end}", file=sys.stderr, flush=True)


def _request(route, data=None):
    request = Request(
        os.environ["ROBOT_API_URL"].rstrip("/") + "/" + route,
        data=json.dumps(data, allow_nan=False).encode() if data is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=90) as response:
        result = json.load(response)
        request_id = response.headers.get("X-Simulation-Request-ID")
        if request_id and os.environ.get("ROBOT_TRACE_REQUESTS") == "1":
            _receipts.append(request_id)
        return result


def describe():
    return _request("describe")


def observe(camera="overview"):
    return _request("observe?" + urlencode({"camera": camera}))


def save_image(observation, path):
    Path(path).write_bytes(base64.b64decode(observation["rgb_png_base64"]))


def step(action):
    return _request("step", action)


def move_pose(position, rotation=None, *, tolerance=0.006, max_steps=160):
    return _request("move_pose", {"position": position, "rotation": rotation,
                                  "tolerance": tolerance, "max_steps": max_steps})


def grip(close, *, position=None):
    return _request("grip", {"close": close, "position": position})


def wait(seconds):
    return _request("wait", {"seconds": seconds})


def finish():
    return _request("finish", {})
