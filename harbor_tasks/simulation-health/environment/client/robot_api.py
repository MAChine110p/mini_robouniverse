import json
import os
from urllib.request import urlopen


def health() -> dict[str, str]:
    """Read the simulation service's health response."""
    base_url = os.environ["ROBOT_API_URL"].rstrip("/")
    with urlopen(f"{base_url}/health", timeout=5) as response:
        return json.load(response)
