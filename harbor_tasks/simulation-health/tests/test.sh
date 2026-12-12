#!/bin/sh
set -eu

mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
cd /app

if python - <<'PY'
import json
import os
from pathlib import Path
from urllib.request import urlopen

expected = {"status": "ok", "service": "simulation"}
if json.loads(Path("health-result.json").read_text()) != expected:
    raise SystemExit("Unexpected submitted health response")
url = os.environ["ROBOT_API_URL"].rstrip("/")
with urlopen(f"{url}/health", timeout=5) as response:
    if json.load(response) != expected:
        raise SystemExit("Unexpected live health response")
if Path("/server").exists() or Path("/var/run/docker.sock").exists():
    raise SystemExit("Simulation files or Docker socket visible from main")
PY
then
    printf '1\n' > /logs/verifier/reward.txt
fi
