"""Tests for the resilient network fallback used by analysis and downloads."""

from __future__ import annotations

import unittest
from unittest import mock

from app.core.network import (
    is_transient_error,
    legacy_handler_options,
    resilient_download,
    resilient_extract_info,
)


class FakeYoutubeDL:
    calls: list[dict] = []
    failures = 0
    download_failures = 0
    error_message = ""

    def __init__(self, options):
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def extract_info(self, url, download=False):
        type(self).calls.append(self.options)
        if type(self).error_message:
            raise RuntimeError(type(self).error_message)
        if len(type(self).calls) <= type(self).failures:
            raise RuntimeError("Unable to download webpage: HTTP Error 0: OK")
        return {"title": "ok", "formats": [{"format_id": "1"}]}

    def download(self, urls):
        type(self).calls.append(self.options)
        if len(type(self).calls) <= type(self).download_failures:
            raise RuntimeError("connection reset by peer")
        return None


class NetworkTests(unittest.TestCase):
    def setUp(self):
        FakeYoutubeDL.calls = []
        FakeYoutubeDL.failures = 0
        FakeYoutubeDL.download_failures = 0
        FakeYoutubeDL.error_message = ""

    def test_transient_markers(self):
        self.assertTrue(is_transient_error(RuntimeError("HTTP Error 0: OK")))
        self.assertTrue(is_transient_error(RuntimeError("connection reset by peer")))
        self.assertTrue(is_transient_error(RuntimeError("timed out")))
        self.assertFalse(is_transient_error(RuntimeError("Unsupported URL")))
        self.assertFalse(is_transient_error(RuntimeError("Private video: sign in")))

    def test_legacy_options_do_not_mutate_original(self):
        original = {"socket_timeout": 10, "retries": 1, "compat_opts": ["foo"]}
        fallback = legacy_handler_options(original)
        self.assertIn("prefer-legacy-http-handler", fallback["compat_opts"])
        self.assertIn("foo", fallback["compat_opts"])
        self.assertEqual(original["compat_opts"], ["foo"])
        self.assertGreaterEqual(fallback["socket_timeout"], 30)
        self.assertGreaterEqual(fallback["retries"], 5)
        self.assertNotIn("prefer-legacy-http-handler", original.get("compat_opts", []))

    def test_analysis_retries_with_legacy_handler(self):
        FakeYoutubeDL.failures = 1
        with mock.patch("app.core.network.YoutubeDL", FakeYoutubeDL), mock.patch(
            "app.core.network.time.sleep"
        ):
            info = resilient_extract_info("https://www.tiktok.com/@x/video/1", {"quiet": True})
        self.assertEqual(info["title"], "ok")
        self.assertEqual(len(FakeYoutubeDL.calls), 2)
        self.assertNotIn("prefer-legacy-http-handler", FakeYoutubeDL.calls[0].get("compat_opts", []))
        self.assertIn("prefer-legacy-http-handler", FakeYoutubeDL.calls[1]["compat_opts"])

    def test_analysis_does_not_retry_non_transient_errors(self):
        FakeYoutubeDL.error_message = "Unsupported URL"
        with mock.patch("app.core.network.YoutubeDL", FakeYoutubeDL):
            with self.assertRaises(RuntimeError):
                resilient_extract_info("https://example.com", {})
        self.assertEqual(len(FakeYoutubeDL.calls), 1)

    def test_download_retries_with_legacy_handler(self):
        FakeYoutubeDL.download_failures = 1
        with mock.patch("app.core.network.YoutubeDL", FakeYoutubeDL), mock.patch(
            "app.core.network.time.sleep"
        ):
            resilient_download("https://www.instagram.com/reel/x", {})
        self.assertEqual(len(FakeYoutubeDL.calls), 2)
        self.assertIn("prefer-legacy-http-handler", FakeYoutubeDL.calls[1]["compat_opts"])


if __name__ == "__main__":
    unittest.main()
