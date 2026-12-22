"""Googlen kalenteripeilaus: keksityt lapset ja osoitteet, ei verkkoa eikä oikeaa Googlea."""
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from oma_wilma.calendar_sync import google_export as g

CFG = {"google": {"owner_email": "vanhempi@example.com", "children": {"Kiia": "kiia@example.com"}}}


class Resp:
    def __init__(self, status=200, body=None):
        self.status_code, self._body, self.content = status, body if body is not None else {}, b"x"

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, existing=()):
        self.calls, self.existing = [], set(existing)

    def request(self, method, url, params=None, json=None, timeout=None):
        path = url[len(g.API):]
        self.calls.append((method, path, json, params))
        if method == "POST" and path == "/calendars":
            return Resp(200, {"id": "cal-kiia"})
        if method == "POST" and path.endswith("/events"):
            return Resp(409) if json["id"] in self.existing else Resp(200, {})
        if method == "DELETE":
            return Resp(404) if "missing" in path else Resp(204, {})
        return Resp(200, {})


def event(**kw):
    base = {"uid": "0123456789abcdef", "kind": "exam", "origin": "koe", "calendar": "Wilma Kiia", "student": "1001",
            "title": "📝Koe: Matikka", "date": date(2026, 12, 24), "notes": "Oppilas: Kiia",
            "alarm": datetime(2026, 12, 22, 18, 0)}
    return {**base, **kw}


class GoogleExportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = mock.patch.object(g, "STATE", Path(tmp.name) / "google_state.json")
        p.start()
        self.addCleanup(p.stop)
        c = mock.patch.object(g, "settings", return_value=CFG)
        c.start()
        self.addCleanup(c.stop)
        self.session = FakeSession()
        self.client = g.Client(self.session)

    def test_creates_calendar_shares_it_and_writes_all_day_event(self):
        self.assertEqual(g.mirror([event()], client=self.client), {"google_saved": 1, "google_removed": 0})
        methods = [(m, p) for m, p, *_ in self.session.calls]
        self.assertEqual(methods[0], ("POST", "/calendars"))
        acl = [c for c in self.session.calls if c[1].endswith("/acl")]
        self.assertEqual([(c[2]["role"], c[2]["scope"]["value"]) for c in acl],
                         [("reader", "kiia@example.com"), ("writer", "vanhempi@example.com")])
        body = [c for c in self.session.calls if c[1].endswith("/events")][0][2]
        self.assertEqual(body["start"], {"date": "2026-12-24"})
        self.assertEqual(body["end"], {"date": "2026-12-25"})            # koko päivän tapahtuman loppu on poissulkeva
        self.assertEqual(body["id"], "0123456789abcdef")
        self.assertIn("[wilma:0123456789abcdef]", body["description"])
        self.assertEqual(body["reminders"]["overrides"], [{"method": "popup", "minutes": 30 * 60}])

    def test_second_run_reuses_calendar_and_updates_existing_event(self):
        g.mirror([event()], client=self.client)
        self.session.calls.clear()
        self.session.existing.add("0123456789abcdef")
        g.mirror([event(title="📝Koe: Matikka 2")], client=self.client)
        self.assertEqual([(m, p.split("/")[-1]) for m, p, *_ in self.session.calls], [("POST", "events"), ("PUT", "0123456789abcdef")])

    def test_other_children_are_ignored_without_credentials(self):
        boom = g.Client(mock.Mock(side_effect=AssertionError("ei saa kutsua")))
        self.assertEqual(g.mirror([event(calendar="Wilma Onni")], client=boom)["google_saved"], 0)

    def test_removal_deletes_and_tolerates_missing(self):
        g.mirror([event()], client=self.client)
        self.session.calls.clear()
        self.assertEqual(g.mirror([], ["0123456789abcdef", "unknown"], client=self.client)["google_removed"], 1)
        self.assertEqual(self.session.calls[0][:2], ("DELETE", "/calendars/cal-kiia/events/0123456789abcdef"))
        self.assertNotIn("0123456789abcdef", g.load_state()["events"])

    def test_event_moving_between_calendars_aborts(self):
        g.mirror([event()], client=self.client)
        cfg = {"google": {"children": {"Kiia": "kiia@example.com", "Onni": "onni@example.com"}}}
        with mock.patch.object(g, "settings", return_value=cfg), self.assertRaises(SystemExit):
            g.mirror([event(calendar="Wilma Onni")], client=self.client)

    def test_calendar_name_must_start_with_prefix(self):
        with self.assertRaises(SystemExit):
            g.ensure_calendar(self.client, g.load_state(), "Perhe", "kiia@example.com")

    def test_reminders_skip_past_alarms_and_cap(self):
        alarms = [datetime(2026, 12, 25, 1, 0)] + [datetime(2026, 12, 24 - i, 18) for i in range(1, 8)]
        got = g.reminder_overrides(date(2026, 12, 24), alarms)
        self.assertEqual(len(got), 5)
        self.assertTrue(all(r["minutes"] >= 0 for r in got))

    def test_bad_email_in_config_aborts(self):
        with self.assertRaises(SystemExit):
            g.children({"google": {"children": {"Kiia": "ei-osoite"}}})

    def test_test_events_one_per_configured_child(self):
        evs = g.test_events(date(2026, 12, 24), "🎅Joulupukki tulee tänään")
        self.assertEqual([(e["calendar"], e["title"]) for e in evs], [("Wilma Kiia", "🎅Joulupukki tulee tänään")])
        self.assertEqual(evs[0]["alarm"], datetime(2026, 12, 23, 18))


if __name__ == "__main__":
    unittest.main()
