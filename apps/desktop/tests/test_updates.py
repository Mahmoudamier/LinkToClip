"""Version comparison and GitHub release update check."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app.updates import (  # noqa: E402
    UpdateCheckError,
    check_for_update,
    is_newer,
    parse_version,
    update_info_from_payload,
)


class UpdateTests(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(parse_version("1.0.4"), (1, 0, 4))
        self.assertEqual(parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version("LinkToClip (Windows) v1.0.10"), (1, 0, 10))
        self.assertEqual(parse_version(""), (0,))

    def test_is_newer(self):
        self.assertTrue(is_newer("1.0.4", "1.0.3"))
        self.assertTrue(is_newer("v2.0.0", "1.9.9"))
        self.assertTrue(is_newer("1.0.10", "1.0.9"))
        self.assertFalse(is_newer("1.0.3", "1.0.3"))
        self.assertFalse(is_newer("1.0.2", "1.0.3"))
        self.assertFalse(is_newer("v1.0.3", "1.0.4"))

    def test_update_info_from_payload(self):
        payload = {
            "tag_name": "v1.0.4",
            "name": "LinkToClip (Windows) v1.0.4",
            "html_url": "https://github.com/Mahmoudamier/LinkToClip_Windows/releases/tag/v1.0.4",
            "published_at": "2026-12-09T00:00:00Z",
            "body": "notes",
            "assets": [
                {
                    "name": "LinkToClip_Windows_Portable.zip",
                    "browser_download_url": "https://example.invalid/LinkToClip_Windows_Portable.zip",
                }
            ],
        }
        info = update_info_from_payload(payload, current="1.0.3")
        self.assertEqual(info.latest, "v1.0.4")
        self.assertTrue(info.is_newer)
        self.assertEqual(info.asset_url, "https://example.invalid/LinkToClip_Windows_Portable.zip")
        self.assertEqual(info.html_url, payload["html_url"])

    def test_update_info_uses_fallback_asset_url(self):
        payload = {"tag_name": "v1.0.4", "html_url": "https://example.invalid/release", "assets": []}
        info = update_info_from_payload(payload, current="1.0.3")
        self.assertTrue(info.asset_url.endswith("LinkToClip_Windows_Portable.zip"))

    def test_update_info_rejects_missing_version(self):
        with self.assertRaises(UpdateCheckError):
            update_info_from_payload({"name": "no version"}, current="1.0.3")

    def test_check_for_update_uses_injected_fetch(self):
        payload = {
            "tag_name": "v1.0.3",
            "name": "LinkToClip (Windows) v1.0.3",
            "html_url": "https://example.invalid/1.0.3",
            "assets": [],
        }
        info = check_for_update("1.0.3", fetch=lambda url, timeout=15.0: payload)
        self.assertFalse(info.is_newer)
        self.assertEqual(info.latest, "v1.0.3")

    def test_check_for_update_wraps_unexpected_errors(self):
        def broken(*_args, **_kwargs):
            raise RuntimeError("boom")

        with self.assertRaises(UpdateCheckError):
            check_for_update("1.0.3", fetch=broken)


if __name__ == "__main__":
    unittest.main()
