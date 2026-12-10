"""Settings and history must round-trip safely from a temp directory."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app.constants import STATUS_COMPLETED  # noqa: E402
from app.history import HistoryStore  # noqa: E402
from app.models import DownloadRecord  # noqa: E402
from app.settings import SettingsStore  # noqa: E402


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_settings_roundtrip_and_validation(self):
        path = self.root / "settings.json"
        store = SettingsStore(path)
        store.save(theme="dark", max_concurrent=99, default_mode="audio")
        reloaded = SettingsStore(path).value
        self.assertEqual(reloaded.theme, "dark")
        self.assertEqual(reloaded.max_concurrent, 5)
        self.assertEqual(reloaded.default_mode, "audio")
        self.assertTrue(reloaded.download_dir)

    def test_settings_survive_corrupt_file(self):
        path = self.root / "settings.json"
        path.write_text("{not json", encoding="utf-8")
        self.assertEqual(SettingsStore(path).value.theme, "light")

    def test_history_roundtrip(self):
        path = self.root / "downloads.json"
        store = HistoryStore(path)
        record = DownloadRecord(
            id="abc", title="Şarkı — تذكرة", url="https://example.com", platform="soundcloud",
            mode="audio", quality_label="128 kbps", format_ext="MP3", status=STATUS_COMPLETED,
            output_path=str(self.root / "file.mp3"),
        )
        store.add(record)
        loaded = HistoryStore(path).records
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0].title, record.title)
        self.assertEqual(loaded[0].status, STATUS_COMPLETED)
        store.remove("abc")
        self.assertEqual(HistoryStore(path).records, [])

    def test_history_clear_completed(self):
        store = HistoryStore(self.root / "downloads.json")
        store.add(DownloadRecord(id="1", title="a", url="u", platform="youtube", mode="video", quality_label="720p", status=STATUS_COMPLETED))
        store.add(DownloadRecord(id="2", title="b", url="u", platform="youtube", mode="video", quality_label="720p"))
        store.clear_completed()
        self.assertEqual([r.id for r in store.records], ["2"])


if __name__ == "__main__":
    unittest.main()
