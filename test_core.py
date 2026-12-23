import tempfile
import unittest
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from core import Journal, normalize, quality, schedule_utc, upload_body, validate


class Tests(unittest.TestCase):
    def test_ist(self):
        self.assertEqual(
            schedule_utc(
                date(2026, 12, 9), time(19), datetime(2026, 12, 8, tzinfo=UTC)
            ),
            "2026-12-09T13:30:00Z",
        )

    def test_past(self):
        with self.assertRaises(ValueError):
            schedule_utc(date(2020, 1, 1), time(19))

    def test_metadata(self):
        d = {
            "title": "Black hole में जाने पर आखिर क्या होगा?",
            "description": "Black hole के अंदर जाने पर शरीर पर क्या असर होता है? इस वीडियो में हम इसे सरल भाषा में समझते हैं।",
            "tags": [
                "black hole",
                "space facts",
                "science hindi",
                "black hole hindi",
                "astronomy",
            ],
            "hashtags": ["#Science", "#Shorts"],
            "primary_keyword": "Black hole",
            "summary": "test",
            "fact_notes": "test",
        }
        m = normalize(d)
        self.assertEqual(
            validate(m["title"], m["description"], m["tags"], m["hashtags"]), []
        )
        self.assertEqual(
            quality(
                m["title"], m["description"], m["tags"], m["hashtags"], m["keyword"]
            )[0],
            100,
        )
        future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
        b = upload_body(
            m["title"],
            m["description"],
            m["tags"],
            m["hashtags"],
            "27",
            False,
            False,
            future,
            "Schedule",
        )
        self.assertEqual(b["status"]["privacyStatus"], "private")
        self.assertEqual(b["status"]["publishAt"], future)
        self.assertNotIn(
            "publishAt",
            upload_body(
                m["title"],
                m["description"],
                m["tags"],
                m["hashtags"],
                "27",
                False,
                False,
                None,
                "Private draft",
            )["status"],
        )

    def test_limits(self):
        self.assertTrue(validate("x" * 101, "test", [], []))
        self.assertTrue(validate("test", "ह" * 2000, [], []))
        self.assertTrue(validate("test", "test", ["x" * 100] * 6, []))

    def test_journal(self):
        with tempfile.TemporaryDirectory() as d:
            j = Journal(Path(d) / "db")
            self.assertTrue(j.reserve("channel", "hash", "a.mp4"))
            self.assertFalse(j.reserve("channel", "hash", "a.mp4"))
            j.record("channel", "hash", "scheduled", "abc", "timestamp")
            self.assertEqual(j.history()[0]["video_id"], "abc")
            j.forget("channel", "hash")
            self.assertEqual(len(j.history()), 1)


if __name__ == "__main__":
    unittest.main()
