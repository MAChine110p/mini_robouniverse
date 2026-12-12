#!/bin/sh
set -eu
mkdir -p /logs/verifier
python - <<'GRADE'
import json
import os
from pathlib import Path

result = json.loads(Path("/state/result.json").read_text(encoding="utf-8"))
if result["episode"] != int(os.environ["DROID_EXPECTED_EPISODE"]):
    raise RuntimeError("Simulation artifact belongs to a different episode")
passed = result["finished"] is True and result["success"] is True
Path("/logs/verifier/reward.txt").write_text(f"{int(passed)}\n")
print(result.get("reason", "Trial was not submitted"))
GRADE
