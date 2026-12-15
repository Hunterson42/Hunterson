"""
Tests for scripts/alarms.py, the key alarm and the figure alarm (D55).
Run from the repository root:  python3 tests/test_alarms.py

The key is read from a local stand-in for OpenRouter, so nothing here touches
the venue. The figure check reads the repository's own assessment files.
"""
import datetime as dt
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import alarms  # noqa: E402

NOW = dt.datetime(2026, 12, 15, 6, 20, tzinfo=dt.timezone.utc)


def key_record(**over):
    rec = {"label": "hunterson-probe", "limit": 40, "limit_remaining": 30.0, "limit_reset": "monthly",
           "usage": 60.0, "usage_daily": 0.4, "usage_weekly": 3.0, "usage_monthly": 10.0, "expires_at": None}
    rec.update(over)
    return rec


class Venue(BaseHTTPRequestHandler):
    key = key_record()
    key_status = 200
    credits = {"total_credits": 100.0, "total_usage": 70.0}
    credits_status = 200
    seen = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        Venue.seen.append((self.path, self.headers.get("Authorization")))
        if self.path.endswith("/key"):
            status, body = Venue.key_status, {"data": Venue.key}
        elif self.path.endswith("/credits"):
            status, body = Venue.credits_status, {"data": Venue.credits}
        else:
            status, body = 404, {}
        out = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)


class JudgeKeyTests(unittest.TestCase):
    def test_plenty_left_is_clear(self):
        alarm, lines = alarms.judge_key(key_record(), None, NOW)
        self.assertFalse(alarm, lines)
        text = "\n".join(lines)
        self.assertIn("$30.00 left", text)
        self.assertIn("Credit balance not read", text)

    def test_less_than_four_dollars_left_is_an_alarm(self):
        alarm, lines = alarms.judge_key(key_record(limit_remaining=3.5, usage_monthly=4.0), None, NOW)
        self.assertTrue(alarm)
        self.assertTrue(any(ln.startswith("ALARM: less than a week's spend") for ln in lines), lines)

    def test_a_week_of_spend_sets_the_warning_when_above_four_dollars(self):
        # $28 spent in 14.26 days is about $13.75 a week; $12 left is under it.
        alarm, _ = alarms.judge_key(key_record(limit_remaining=12.0, usage_monthly=28.0), None, NOW)
        self.assertTrue(alarm)
        alarm, _ = alarms.judge_key(key_record(limit_remaining=15.0, usage_monthly=25.0), None, NOW)
        self.assertFalse(alarm)

    def test_week_of_spend(self):
        self.assertAlmostEqual(alarms.week_of_spend(14.0, dt.datetime(2026, 12, 15, 0, 0)), 7.0)
        # the first day of a month counts as one day, so an early morning does not alarm on a few cents
        self.assertAlmostEqual(alarms.week_of_spend(0.5, dt.datetime(2027, 1, 1, 6, 0)), 3.5)

    def test_no_limit_is_not_an_alarm(self):
        alarm, lines = alarms.judge_key(key_record(limit=None, limit_remaining=None), None, NOW)
        self.assertFalse(alarm)
        self.assertTrue(any("no spending limit of its own" in ln for ln in lines))

    def test_an_expiring_key_is_an_alarm(self):
        alarm, lines = alarms.judge_key(key_record(expires_at="2026-12-20T00:00:00Z"), None, NOW)
        self.assertTrue(alarm)
        self.assertTrue(any("expires on 20 December 2026" in ln for ln in lines), lines)
        alarm, _ = alarms.judge_key(key_record(expires_at="2027-06-01T00:00:00Z"), None, NOW)
        self.assertFalse(alarm)

    def test_balance_under_ten_dollars_is_an_alarm(self):
        alarm, lines = alarms.judge_key(key_record(), {"total_credits": 50.0, "total_usage": 45.5}, NOW)
        self.assertTrue(alarm)
        self.assertIn("Credit balance $4.50.", lines)
        alarm, _ = alarms.judge_key(key_record(), {"total_credits": 50.0, "total_usage": 30.0}, NOW)
        self.assertFalse(alarm)

    def test_projection_to_month_end(self):
        _, lines = alarms.judge_key(key_record(usage_monthly=14.26), None, NOW)
        self.assertTrue(any(ln.startswith("At this rate the month ends near") for ln in lines))


class CheckKeyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Venue)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        alarms.OPENROUTER = f"http://127.0.0.1:{cls.server.server_address[1]}/api/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Venue.key, Venue.key_status = key_record(), 200
        Venue.credits_status = 200
        Venue.seen = []

    def test_reads_the_key_with_the_probe_key_only(self):
        code, lines = alarms.check_key({"OPENROUTER_API_KEY": "probe-key"}, NOW)
        self.assertEqual(code, alarms.CLEAR, lines)
        self.assertEqual(Venue.seen, [("/api/v1/key", "Bearer probe-key")])
        self.assertNotIn("probe-key", "\n".join(lines), "the report never carries a key")

    def test_low_limit_is_an_alarm(self):
        Venue.key = key_record(limit_remaining=2.0)
        code, _ = alarms.check_key({"OPENROUTER_API_KEY": "probe-key"}, NOW)
        self.assertEqual(code, alarms.ALARM)

    def test_a_key_that_no_longer_works(self):
        Venue.key_status = 401
        code, lines = alarms.check_key({"OPENROUTER_API_KEY": "old-key"}, NOW)
        self.assertEqual(code, alarms.UNREAD)
        self.assertIn("HTTP 401", lines[0])

    def test_no_key_set(self):
        code, _ = alarms.check_key({}, NOW)
        self.assertEqual(code, alarms.UNREAD)

    def test_balance_read_with_a_management_key(self):
        code, lines = alarms.check_key({"OPENROUTER_API_KEY": "probe-key", "OPENROUTER_MANAGEMENT_KEY": "mgmt"}, NOW)
        self.assertEqual(code, alarms.CLEAR, lines)
        self.assertIn(("/api/v1/credits", "Bearer mgmt"), Venue.seen)
        self.assertIn("Credit balance $30.00.", lines)

    def test_balance_refused_is_an_alarm(self):
        Venue.credits_status = 403
        code, lines = alarms.check_key({"OPENROUTER_API_KEY": "probe-key", "OPENROUTER_MANAGEMENT_KEY": "x"}, NOW)
        self.assertEqual(code, alarms.ALARM)
        self.assertTrue(any("HTTP 403" in ln for ln in lines))
        self.assertFalse(any(ln.startswith("Credit balance not read") for ln in lines))


class FigureTests(unittest.TestCase):
    def have(self, day):
        if not os.path.isdir(os.path.join(ROOT, "data", "assessments", day)):
            self.skipTest(f"no assessments for {day} in this copy")

    def test_a_published_day_is_clear(self):
        self.have("2026-12-15")
        code, lines = alarms.check_figure("2026-12-15")
        self.assertEqual(code, alarms.CLEAR, lines)
        self.assertIn("published, from 9 of 9", lines[0])

    def test_16_november_would_have_failed_the_alarm(self):
        self.have("2026-11-16")
        code, lines = alarms.check_figure("2026-11-16")
        self.assertEqual(code, alarms.ALARM)
        self.assertIn("no price published for 2026-11-16", lines[0])
        self.assertIn("0 contributors, below the minimum of 5", lines[0])

    def test_no_assessment_yet(self):
        code, _ = alarms.check_figure("2026-12-25")
        self.assertEqual(code, alarms.NOTHING_YET)

    def test_every_published_day_is_clear(self):
        days = sorted(d for d in os.listdir(os.path.join(ROOT, "data", "assessments")) if d >= "2026-11-03")
        if not days:
            self.skipTest("no assessments in this copy")
        failed = [d for d in days if alarms.check_figure(d)[0] != alarms.CLEAR]
        self.assertEqual(failed, ["2026-11-16"], "only 16 November had no price")


if __name__ == "__main__":
    unittest.main()
