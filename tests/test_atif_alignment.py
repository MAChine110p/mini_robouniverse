import unittest
from pathlib import Path

from training.align_atif import align_requests, request_index
from simulation.trajectory import TrajectoryRecorder


class AtifAlignmentTests(unittest.TestCase):
    def setUp(self):
        recorder = TrajectoryRecorder({"frame": 0})
        recorder.record_observe("none")
        recorder.record_step([0] * 7, {"frame": 1})
        recorder.record_control("step", 0)
        recorder.record_finish()
        self.trace = recorder.payload()
        self.trace_id = recorder.trace_id

    def step(self, step_id, start, end):
        call_id = f"call_{step_id}"
        return {
            "step_id": step_id,
            "tool_calls": [{"tool_call_id": call_id}],
            "observation": {"results": [{
                "source_call_id": call_id,
                "content": [{"type": "text",
                             "text": f'{{"output":"first line\\nSIM_REQUEST_RANGE={self.trace_id}:{start}-{end}\\n"}}'}],
            }]},
        }

    def align(self, *steps):
        return align_requests(
            {"steps": steps}, Path("trajectory.json"), request_index(self.trace),
        )[0]

    def test_receipt_ranges_map_to_tool_results(self):
        requests = self.align(self.step(5, 0, 2), self.step(6, 2, 3))
        self.assertEqual([r["tool_call_id"] for r in requests], ["call_5", "call_5", "call_6"])
        self.assertEqual((requests[1]["start"], requests[1]["end"]), (0, 1))
        self.assertEqual(requests[2]["at"], 1)

    def test_missing_receipt_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing ATIF tool results"):
            self.align(self.step(5, 0, 2))

    def test_receipt_claimed_by_two_calls_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "multiple tool calls"):
            self.align(self.step(5, 0, 2), self.step(6, 1, 3))

    def test_control_interval_gap_is_rejected(self):
        self.trace["requests"][1]["start"] = 1
        with self.assertRaisesRegex(ValueError, "Invalid control interval"):
            request_index(self.trace)


if __name__ == "__main__":
    unittest.main()
