"""Exercise the actual Streamlit UI in an isolated copy with simulated providers."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from core import Journal


class DashboardTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy(Path(__file__).with_name("app.py"), self.root)
        self.service = self.enterContext(patch("services.youtube_service"))
        self.enterContext(
            patch(
                "services.channel_info",
                return_value={"id": "demo", "title": "Test channel"},
            )
        )
        self.upload = self.enterContext(
            patch(
                "services.upload",
                return_value={"id": "sample", "status": {"privacyStatus": "private"}},
            )
        )
        self.read = self.enterContext(
            patch(
                "services.read_video",
                return_value={"status": {"privacyStatus": "private"}},
            )
        )
        self.app = AppTest.from_file(
            str(self.root / "app.py"), default_timeout=15
        ).run()
        self.assertFalse(self.app.exception)

    def button(self, prefix):
        return next(b for b in self.app.button if b.label.startswith(prefix))

    def prepare(self):
        a = self.app
        self.button("Connect YouTube").click().run()
        a.get("file_uploader")[0].upload(
            "example.mp4", b"mocked content", "video/mp4"
        ).run()
        a.text_input(key="title").set_value("Copper pipe experiment")
        a.text_area(key="desc").set_value("Testing the magnet.")
        a.radio(key="audience").set_value("No, not made for kids")
        a.radio(key="synthetic").set_value("No").run()
        self.assertFalse(a.exception)
        a.checkbox(key="review").check().run()
        self.assertFalse(self.button("Upload private").disabled)

    def test_example_needs_no_login(self):
        self.button("Try a Hindi").click().run()
        self.assertEqual(self.app.metric[0].value, "100/100")
        self.assertTrue(self.button("Upload private").disabled)
        self.service.assert_not_called()

    def test_change_schedule_removes_approval(self):
        self.prepare()
        self.app.radio[0].set_value("Schedule").run()
        self.assertFalse(self.app.checkbox(key="review").value)
        self.assertTrue(self.button("Upload & schedule").disabled)
        self.upload.assert_not_called()

    def test_duplicate_blocked(self):
        self.prepare()
        for _ in range(2):
            self.button("Upload private").click().run()
            self.assertFalse(self.app.exception)
        self.upload.assert_called_once()
        self.assertEqual(
            Journal(self.root / "local_data/uploads.sqlite3").history()[0]["state"],
            "private",
        )

    def test_missing_lookup_does_not_confirm(self):
        self.prepare()
        self.read.side_effect = RuntimeError("failed")
        self.button("Upload private").click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(
            Journal(self.root / "local_data/uploads.sqlite3").history()[0]["state"],
            "check Studio",
        )

    def test_new_file_clears_metadata(self):
        self.prepare()
        a = self.app
        a.get("file_uploader")[0].clear().run()
        a.get("file_uploader")[0].upload("new.mp4", b"new content", "video/mp4").run()
        self.assertFalse(a.exception)
        self.assertFalse(a.text_input(key="title").value)
        self.assertFalse(a.checkbox(key="review").value)
        self.assertEqual(a.radio(key="audience").value, "Select audience")
