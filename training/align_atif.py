"""Align a successful Harbor ATIF trial with its MuJoCo request and control timeline."""

import argparse
import base64
import hashlib
import json
import re
import tempfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .train_sft import _verifier_reward


RECEIPT = re.compile(r"SIM_REQUEST_RANGE=([0-9a-f]{32}):(\d{1,9})-(\d{1,9})")
REQUEST_ID = re.compile(r"[0-9a-f]{32}:\d+")
CONTROL_ROUTES = {"step", "step_chunk", "move_pose", "grip", "wait"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def control_trace(result):
    if result.get("finished") is not True or result.get("success") is not True:
        raise ValueError("Simulation did not finish successfully")
    if "episode" in result:
        return result["trajectory"]["control"]
    return result["trajectory_candidate"]


def request_index(trace):
    if trace.get("schema_version") != 1:
        raise ValueError("Unsupported simulation trajectory schema")
    actions, observations = trace["actions"], trace["observations"]
    if not actions or len(observations) != len(actions) + 1:
        raise ValueError("Expected N control actions and N+1 observations")

    indexed = {}
    cursor = 0
    requests = trace["requests"]
    for index, request in enumerate(requests):
        request_id = request.get("request_id", "")
        if (not REQUEST_ID.fullmatch(request_id) or request_id in indexed
                or int(request_id.rsplit(":", 1)[1]) != index):
            raise ValueError("Missing or repeated simulation request ID. Collect with request tracing enabled.")
        kind = request["type"]
        if kind in {"observe", "finish"}:
            if request["at"] != cursor or (kind == "finish" and index != len(requests) - 1):
                raise ValueError(f"Misplaced {kind} request {index}")
        elif kind in CONTROL_ROUTES:
            start, end = request["start"], request["end"]
            if start != cursor or not start <= end <= len(actions) or request.get("interrupted"):
                raise ValueError(f"Invalid control interval at request {index}")
            cursor = end
        else:
            raise ValueError(f"Unsupported simulation route {kind!r}")
        indexed[request_id] = (index, request)
    if not requests or requests[-1]["type"] != "finish" or cursor != len(actions):
        raise ValueError("Incomplete simulation request timeline")
    return indexed


def align_requests(atif, atif_path, indexed):
    owners = {}
    images = []
    for step in atif["steps"]:
        if step.get("is_copied_context"):
            continue
        call_ids = {call["tool_call_id"] for call in step.get("tool_calls") or []}
        for result in (step.get("observation") or {}).get("results", []):
            call_id = result.get("source_call_id")
            owner = {"step_id": step["step_id"], "tool_call_id": call_id}
            content = result.get("content")
            parts = [{"type": "text", "text": content}] if isinstance(content, str) else content or []
            for part in parts:
                if part["type"] == "text":
                    for trace_id, start, end in RECEIPT.findall(part["text"]):
                        start, end = int(start), int(end)
                        if call_id not in call_ids or not 0 <= start < end <= len(indexed):
                            raise ValueError(f"Invalid simulation receipt range {trace_id}:{start}-{end}")
                        for index in range(start, end):
                            request_id = f"{trace_id}:{index}"
                            if request_id not in indexed:
                                raise ValueError(f"Unmatched simulation receipt {request_id}")
                            if owners.setdefault(request_id, owner) != owner:
                                raise ValueError(f"Simulation receipt {request_id} occurs in multiple tool calls")
                if part["type"] == "image" and call_id in call_ids:
                    source = part.get("source") or {}
                    if path := source.get("path"):
                        file = (atif_path.parent / path).resolve()
                        if not file.is_relative_to(atif_path.parent.resolve()):
                            raise ValueError(f"Image reference leaves the ATIF directory: {path}")
                        images.append({**owner, "path": path, "sha256": digest(file.read_bytes())})

    missing = indexed.keys() - owners.keys()
    if missing:
        raise ValueError(f"Missing ATIF tool results for {len(missing)} simulation requests")

    image_requests = defaultdict(list)
    aligned = []
    for request_id, (index, request) in indexed.items():
        entry = {"request_index": index, **owners[request_id]}
        entry.update({key: value for key, value in request.items() if key != "rgb_png_base64"})
        if image := request.get("rgb_png_base64"):
            entry["image_sha256"] = digest(base64.b64decode(image, validate=True))
            image_requests[entry["image_sha256"]].append(request_id)
        aligned.append(entry)

    for image in images:
        # A file can be displayed by a separate call. Identical frames retain all matches.
        image["request_ids"] = image_requests[image["sha256"]]
    return aligned, images


def send(base_url, route, *, method="GET", body=None):
    request = Request(
        base_url.rstrip("/") + "/" + route,
        method=method,
        data=None if body is None else json.dumps(body, allow_nan=False).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def compare(expected, actual, label):
    if expected != actual:
        raise ValueError(f"Replay differs at {label}")


def replay_trial(result, trace, base_url, result_path):
    """Drive a fresh matching simulation using only recorded public requests."""
    droid = "episode" in result
    initial = json.loads(result_path.read_text())
    scene_key = "episode" if droid else "seed"
    compare(result[scene_key], initial[scene_key], scene_key)
    if initial["finished"] or initial.get("actions", 0):
        raise ValueError("Replay server must start a fresh, unused trial")

    commands = result["trajectory"]["commands"] if droid else []
    command_cursor = 0
    for request in trace["requests"]:
        kind = request["type"]
        if kind == "observe":
            send(base_url, "observe?" + urlencode({"camera": request["camera"]}))
        elif kind == "finish":
            send(base_url, "finish", method="POST")
        else:
            if droid:
                compare(command_cursor, request["command"], "command index")
                command = commands[command_cursor]
                compare(kind, command["operation"], f"command {command_cursor} operation")
                body = command["parameters"]
                if kind == "step":
                    body = body["action"]
                command_cursor += 1
            else:
                start, end = request["start"], request["end"]
                body = trace["actions"][start] if kind == "step" else trace["actions"][start:end]
            send(base_url, kind, method="POST", body=body)
    compare(len(commands), command_cursor, "command coverage")

    replayed_result = json.loads(result_path.read_text())
    replayed = control_trace(replayed_result)
    for field in ("observations", "actions", "requests"):
        compare(len(trace[field]), len(replayed[field]), f"{field} length")
        for index, (expected, actual) in enumerate(zip(trace[field], replayed[field])):
            if field == "requests":
                expected = {key: value for key, value in expected.items() if key != "request_id"}
                actual = {key: value for key, value in actual.items() if key != "request_id"}
            compare(expected, actual, f"{field}[{index}]")
    if droid:
        compare(commands, replayed_result["trajectory"]["commands"], "DROID commands")
        for index, (expected, actual) in enumerate(zip(
            result["trajectory"]["observations"], replayed_result["trajectory"]["observations"], strict=True
        )):
            compare(expected, actual, f"command observation {index}")
    compare(
        {key: value for key, value in result.items() if key not in {"trajectory", "trajectory_candidate"}},
        {key: value for key, value in replayed_result.items() if key not in {"trajectory", "trajectory_candidate"}},
        "terminal verification",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path, help="Harbor trial directory")
    parser.add_argument("--replay-url", required=True, help="Fresh matching MuJoCo Simulation Server")
    parser.add_argument("--replay-result", type=Path, required=True, help="Live result file of the replay server")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    atif_path = args.trial / "agent/trajectory.json"
    simulation_path = args.trial / "artifacts/simulation-result.json"
    output = args.output.resolve()
    try:
        protected = (atif_path, simulation_path, args.replay_result)
        if output.exists() or output in {path.resolve() for path in protected}:
            raise ValueError("Output must be a new file")
        if _verifier_reward(atif_path) != 1:
            raise ValueError("Harbor independent verifier reward must be 1")
        atif_data, sim_data = atif_path.read_bytes(), simulation_path.read_bytes()
        atif, simulation = json.loads(atif_data), json.loads(sim_data)
        trace = control_trace(simulation)
        requests, images = align_requests(atif, atif_path, request_index(trace))
        replay_trial(simulation, trace, args.replay_url, args.replay_result)
        alignment = {
            "schema_version": 1,
            "session_id": atif["session_id"],
            "atif_sha256": digest(atif_data),
            "simulation_result_sha256": digest(sim_data),
            "verifier_reward": 1,
            "replay": {
                "actions": len(trace["actions"]),
                "observations": len(trace["observations"]),
                "camera_frames": sum("image_sha256" in request for request in requests),
            },
            "requests": requests,
            "atif_images": images,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent) as stream:
            json.dump(alignment, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            # Publish atomically and fail if another process already chose this path.
            output.hardlink_to(stream.name)
        print(f"Aligned {len(requests)} requests and replayed {len(trace['actions'])} actions. {output}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Alignment failed: {error}\n")


if __name__ == "__main__":
    main()
