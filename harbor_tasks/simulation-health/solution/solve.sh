#!/bin/sh
set -eu

cd /app
python - <<'PY'
import json
from pathlib import Path

from robot_api import health

Path("health-result.json").write_text(json.dumps(health()) + "\n")
PY
