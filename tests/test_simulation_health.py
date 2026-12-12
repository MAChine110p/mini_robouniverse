"""Unit tests for the simulation-health FastAPI server and Python client."""

import json
import sys
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from fastapi.testclient import TestClient

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_SERVER_DIR = _PROJECT_ROOT / "harbor_tasks" / "simulation-health" / "environment" / "server"
_CLIENT_DIR = _PROJECT_ROOT / "harbor_tasks" / "simulation-health" / "environment" / "client"

for _directory in (str(_SERVER_DIR), str(_CLIENT_DIR)):
    if _directory not in sys.path:
        sys.path.insert(0, _directory)

import robot_api  # noqa: E402
import simulation_health  # noqa: E402

EXPECTED_PAYLOAD = {"status": "ok", "service": "simulation"}


def make_urlopen_response(payload):
    """Build a mock urlopen context manager yielding JSON text."""
    context_manager = MagicMock()
    context_manager.__enter__.return_value = StringIO(json.dumps(payload))
    context_manager.__exit__.return_value = False
    return context_manager


class SimulationHealthServerTest(unittest.TestCase):
    """Cover the FastAPI /health endpoint (simulation_health.py)."""

    def setUp(self):
        self.client = TestClient(simulation_health.app)

    def test_health_endpoint_returns_expected_json(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), EXPECTED_PAYLOAD)

    def test_health_response_content_type_is_json(self):
        response = self.client.get("/health")
        self.assertIn("application/json", response.headers["content-type"])

    def test_health_endpoint_rejects_post(self):
        response = self.client.post("/health")
        self.assertEqual(response.status_code, 405)

    def test_docs_and_openapi_urls_are_disabled(self):
        for path in ("/docs", "/redoc", "/openapi.json"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_health_route_is_registered_with_get_only(self):
        health_routes = [route for route in simulation_health.app.routes if route.path == "/health"]
        self.assertEqual(len(health_routes), 1)
        self.assertEqual(health_routes[0].methods, {"GET"})


class RobotApiClientTest(unittest.TestCase):
    """Cover the robot_api.health() client (robot_api.py)."""

    def test_health_returns_parsed_json_from_server(self):
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000/"}):
            with patch.object(robot_api, "urlopen", return_value=make_urlopen_response(EXPECTED_PAYLOAD)) as mock_urlopen:
                result = robot_api.health()

        self.assertEqual(result, EXPECTED_PAYLOAD)
        mock_urlopen.assert_called_once_with("http://simulation:8000/health", timeout=5)

    def test_health_strips_trailing_slashes_from_base_url(self):
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000///"}):
            with patch.object(robot_api, "urlopen", return_value=make_urlopen_response(EXPECTED_PAYLOAD)) as mock_urlopen:
                robot_api.health()

        mock_urlopen.assert_called_once_with("http://simulation:8000/health", timeout=5)

    def test_health_accepts_base_url_without_trailing_slash(self):
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000"}):
            with patch.object(robot_api, "urlopen", return_value=make_urlopen_response(EXPECTED_PAYLOAD)) as mock_urlopen:
                robot_api.health()

        mock_urlopen.assert_called_once_with("http://simulation:8000/health", timeout=5)

    def test_health_uses_five_second_timeout(self):
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000"}):
            with patch.object(robot_api, "urlopen", return_value=make_urlopen_response(EXPECTED_PAYLOAD)) as mock_urlopen:
                robot_api.health()

        self.assertEqual(mock_urlopen.call_args.kwargs["timeout"], 5)

    def test_health_raises_key_error_when_env_var_missing(self):
        environment = robot_api.os.environ.copy()
        environment.pop("ROBOT_API_URL", None)
        with patch.dict(robot_api.os.environ, environment, clear=True):
            with self.assertRaises(KeyError):
                robot_api.health()

    def test_health_propagates_urlopen_error(self):
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000"}):
            with patch.object(robot_api, "urlopen", side_effect=URLError("connection refused")):
                with self.assertRaises(URLError):
                    robot_api.health()

    def test_health_propagates_invalid_json_from_server(self):
        context_manager = MagicMock()
        context_manager.__enter__.return_value = StringIO("not valid json")
        context_manager.__exit__.return_value = False
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000"}):
            with patch.object(robot_api, "urlopen", return_value=context_manager):
                with self.assertRaises(json.JSONDecodeError):
                    robot_api.health()

    def test_health_returns_server_payload_unchanged(self):
        payload = {"status": "ok", "service": "simulation", "extra": "field"}
        with patch.dict(robot_api.os.environ, {"ROBOT_API_URL": "http://simulation:8000/"}):
            with patch.object(robot_api, "urlopen", return_value=make_urlopen_response(payload)):
                result = robot_api.health()

        self.assertEqual(result, payload)


if __name__ == "__main__":
    unittest.main()
