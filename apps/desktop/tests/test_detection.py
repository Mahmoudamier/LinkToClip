"""URL detection and normalisation tests for every supported platform."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app.detection import detect_platform, normalize_url  # noqa: E402
from app.extraction.registry import detect_provider  # noqa: E402
from app.models import Platform  # noqa: E402


class DetectionTests(unittest.TestCase):
    def test_all_supported_platforms(self):
        cases = {
            Platform.YOUTUBE: [
                "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "https://youtu.be/dQw4w9WgXcQ",
                "https://youtube.com/shorts/abc123",
                "https://m.youtube.com/watch?v=abc123",
                "https://music.youtube.com/watch?v=abc123",
                "https://www.youtube.com/playlist?list=PL123456",
            ],
            Platform.FACEBOOK: [
                "https://www.facebook.com/watch/?v=123456",
                "https://fb.watch/abc123/",
                "https://m.facebook.com/story.php?story_fbid=123&id=456",
                "https://www.facebook.com/reel/123456789/",
            ],
            Platform.INSTAGRAM: [
                "https://www.instagram.com/reel/ABC123/",
                "https://instagr.am/p/XYZ/",
                "https://www.instagram.com/tv/ABC/",
                "https://www.instagram.com/p/ABC/?igshid=xyz",
            ],
            Platform.TIKTOK: [
                "https://www.tiktok.com/@user/video/7123456789",
                "https://vm.tiktok.com/ZMabc123/",
                "https://vt.tiktok.com/ZSabc/",
                "https://www.tiktok.com/t/ZTRabc/",
            ],
            Platform.SOUNDCLOUD: [
                "https://soundcloud.com/artist/track-name",
                "https://on.soundcloud.com/abc123",
                "https://soundcloud.app.goo.gl/abc",
                "https://w.soundcloud.com/player/?url=https://soundcloud.com/a/b",
            ],
        }
        for expected, urls in cases.items():
            for url in urls:
                with self.subTest(url=url):
                    self.assertEqual(detect_platform(url), expected)
                    provider = detect_provider(url)
                    self.assertIsNotNone(provider, url)
                    self.assertEqual(provider.key, expected)

    def test_unsupported_urls(self):
        for url in ("https://vimeo.com/123", "https://example.com/video/1", "not a link at all", ""):
            with self.subTest(url=url):
                self.assertIsNone(detect_platform(url))
                self.assertIsNone(detect_provider(url))

    def test_normalization_removes_tracking(self):
        url = "https://www.youtube.com/watch?v=abc&utm_source=share&fbclid=xyz"
        self.assertEqual(normalize_url(url), "https://www.youtube.com/watch?v=abc")
        self.assertEqual(normalize_url("  youtu.be/abc  "), "https://youtu.be/abc")
        self.assertEqual(
            normalize_url("https://www.tiktok.com/@user/video/7123456789/?utm_source=share"),
            "https://www.tiktok.com/@user/video/7123456789",
        )

    def test_pasted_share_text(self):
        cases = {
            "Watch this video on TikTok! https://vm.tiktok.com/ZMabc123/": Platform.TIKTOK,
            "✅ تيك توك: https://www.tiktok.com/t/ZTRabc/": Platform.TIKTOK,
            "https://www.tiktok.com/@user/video/7123456789.": Platform.TIKTOK,
            "vm.tiktok.com/ZMabc123": Platform.TIKTOK,
            "تحقق من هذا الفيديو: https://fb.watch/abc123/، رائع": Platform.FACEBOOK,
            "Check this: https://www.youtube.com/watch?v=abc&si=xyz": Platform.YOUTUBE,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(detect_platform(text), expected)
                provider = detect_provider(text)
                self.assertIsNotNone(provider)
                self.assertEqual(provider.key, expected)

    def test_malformed_url_does_not_raise(self):
        for text in ("✅ تيك توك: https://vm.tiktok.com:bad/ZMabc/", "not a link at all"):
            with self.subTest(text=text):
                self.assertEqual(detect_platform(text), None)
                self.assertEqual(normalize_url(text), "")


if __name__ == "__main__":
    unittest.main()
