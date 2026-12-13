"""Verify alarm events, missing data and bounded persisted history."""

from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "heat_pump_curve_optimizer"
spec = importlib.util.spec_from_file_location("alarm_history_test", ROOT / "alarm_history.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
AlarmHistory = module.AlarmHistory
START = datetime(2026, 12, 13, tzinfo=timezone.utc)


class AlarmHistoryTests(unittest.TestCase):
    def test_records_clearance_and_observed_alarm_start(self):
        history = AlarmHistory()
        history.observe(101, False, START)
        history.observe(101, True, START + timedelta(minutes=1))
        history.observe(101, False, START + timedelta(minutes=2))
        self.assertEqual(history.active, {})
        self.assertEqual(history.recent, [{
            "address": 101,
            "started": (START + timedelta(minutes=1)).isoformat(),
            "cleared": (START + timedelta(minutes=2)).isoformat(),
        }])

    def test_unknown_does_not_create_false_clearance_or_start_time(self):
        history = AlarmHistory()
        history.observe(101, False, START)
        history.observe(101, True, START + timedelta(minutes=1))
        history.observe(101, None, START + timedelta(minutes=2))
        history.observe(101, False, START + timedelta(minutes=3))
        self.assertEqual(history.recent, [])
        history.observe(101, None, START + timedelta(minutes=4))
        history.observe(101, True, START + timedelta(minutes=5))
        self.assertIsNone(history.active[101])
        history.observe(101, False, START + timedelta(minutes=6))
        self.assertIsNone(history.recent[0]["started"])

    def test_limits_to_ten_and_merges_persisted_without_duplicates(self):
        history = AlarmHistory()
        for index in range(12):
            history.observe(101, False, START)
            history.observe(101, True, START + timedelta(minutes=index * 2 + 1))
            history.observe(101, False, START + timedelta(minutes=index * 2 + 2))
        self.assertEqual(len(history.recent), 10)
        recent = history.recent.copy()
        recorder_duplicate = {
            **recent[0], "cleared": (START + timedelta(minutes=24, seconds=1)).isoformat()
        }
        history.merge_recent([recorder_duplicate, {"address": 102, "cleared": "invalid"}])
        self.assertEqual(len(history.recent), 10)
        self.assertEqual(history.recent[0], recorder_duplicate)
        self.assertEqual(
            history.recent[0]["cleared"], (START + timedelta(minutes=24, seconds=1)).isoformat()
        )


if __name__ == "__main__":
    unittest.main()
