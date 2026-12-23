"""No network calls, real credentials or user media."""

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from pathlib import Path
from unittest.mock import Mock

from core import Journal, confirmed_state, normalize, reset_review, schedule_utc
from services import channel_info, read_video


class SafetyTests(unittest.TestCase):
    def test_exact_time_in_another_offset(self):
        status = {"privacyStatus": "private", "publishAt": "2030-01-01T08:00:00+05:30"}
        self.assertEqual(confirmed_state(status, "2030-01-01T02:30:00Z"), "scheduled")

    def test_failed_or_mismatched_schedules(self):
        expected = "2030-01-01T02:30:00Z"
        private = {"privacyStatus": "private", "publishAt": expected}
        for status in [
            None,
            {},
            {**private, "privacyStatus": "public"},
            {**private, "uploadStatus": "rejected"},
            {**private, "uploadStatus": "failed"},
            {**private, "publishAt": "2030-01-01T02:30:01Z"},
            {**private, "publishAt": "2030-01-01T02:30:00"},
            {**private, "publishAt": "invalid"},
            {"privacyStatus": "private"},
        ]:
            with self.subTest(status=status):
                self.assertEqual(confirmed_state(status, expected), "check Studio")

    def test_draft_without_release_time(self):
        self.assertEqual(confirmed_state({"privacyStatus": "private"}, None), "private")
        self.assertEqual(
            confirmed_state(
                {"privacyStatus": "private", "publishAt": "2030-02-02T00:00:00Z"}, None
            ),
            "check Studio",
        )

    def test_ist_midnight(self):
        now = datetime(2027, 1, 1, tzinfo=UTC)
        self.assertEqual(
            schedule_utc(date(2027, 1, 2), time(0, 1), now), "2027-01-01T18:31:00Z"
        )
        with self.assertRaises(ValueError):
            schedule_utc(date(2027, 1, 1), time(5, 32), now)

    def test_reconfirm_on_edit(self):
        state = {}
        reset_review(state, ("A", 8))
        state["review"] = True
        reset_review(state, ("A", 8))
        self.assertTrue(state["review"])
        reset_review(state, ("A", 18))
        self.assertFalse(state["review"])

    def test_incomplete_metadata(self):
        for data in (None, {}, {"title": "One"}, ["title"]):
            with self.assertRaises(ValueError):
                normalize(data)

    def test_race_and_channel_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = Journal(Path(folder) / "receipts.db")
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(
                    pool.map(
                        lambda n: journal.reserve("A", "same", f"{n}.mp4"), range(4)
                    )
                )
            self.assertEqual(sum(results), 1)
            self.assertTrue(journal.reserve("B", "same", "clip.mp4"))
            journal.record("A", "same", "uncertain")
            journal.forget("A", "same")
            self.assertEqual([r["channel"] for r in journal.history()], ["B"])

    def test_unavailable_video(self):
        svc = Mock()
        svc.videos.return_value.list.return_value.execute.return_value = {"items": []}
        with self.assertRaises(RuntimeError):
            read_video(svc, "missing")

    def test_ambiguous_channel(self):
        svc = Mock()
        svc.channels.return_value.list.return_value.execute.return_value = {
            "items": [{}, {}]
        }
        with self.assertRaises(RuntimeError):
            channel_info(svc)
