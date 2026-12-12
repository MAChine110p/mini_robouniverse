"""Record an episode's control transitions at the simulation boundary."""

from copy import deepcopy
from uuid import uuid4


class TrajectoryRecorder:
    """Action i takes observation i to observation i + 1."""

    def __init__(self, initial_observation):
        self.observations = [deepcopy(initial_observation)]
        self.actions = []
        self.requests = []
        self.trace_id = uuid4().hex

    def record_step(self, action, observation):
        action, observation = deepcopy((action, observation))
        self.actions.append(action)
        self.observations.append(observation)

    def _record_request(self, entry):
        request_id = f"{self.trace_id}:{len(self.requests)}"
        self.requests.append({"request_id": request_id, **entry})
        return request_id

    def record_control(self, kind, start, **metadata):
        return self._record_request({"type": kind, "start": start, "end": len(self.actions), **metadata})

    def record_observe(self, camera, image=None):
        request = {"type": "observe", "at": len(self.actions), "camera": camera}
        if image is not None:
            request["rgb_png_base64"] = image
        return self._record_request(request)

    def record_finish(self):
        return self._record_request({"type": "finish", "at": len(self.actions)})

    def payload(self):
        return {
            "schema_version": 1,
            "observations": self.observations,
            "actions": self.actions,
            "requests": self.requests,
        }
