"""Quality option construction must reflect only genuinely available formats."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app.core.format_logic import build_quality_options, human_size  # noqa: E402


def fmt(format_id, ext, height=None, vcodec="none", acodec="none", tbr=0, abr=0, size=None):
    return {
        "format_id": format_id,
        "ext": ext,
        "height": height,
        "width": height,
        "vcodec": vcodec,
        "acodec": acodec,
        "tbr": tbr,
        "abr": abr,
        "fps": 30,
        "filesize": size,
        "filesize_approx": size,
    }


SAMPLE = {
    "duration": 600,
    "formats": [
        fmt("18", "mp4", 360, "h264", "aac", 500, 128, 30_000_000),
        fmt("22", "mp4", 720, "h264", "aac", 1500, 128, 90_000_000),
        fmt("136", "webm", 1080, "vp9", "none", 3000, 0, 120_000_000),
        fmt("140", "m4a", None, "none", "mp4a", 128, 128, 9_000_000),
        fmt("251", "webm", None, "none", "opus", 192, 192, 14_000_000),
        fmt("sb0", "mhtml", None, "none", "none", 0, 0, 1000),
    ],
}


class FormatLogicTests(unittest.TestCase):
    def test_video_options_sorted_and_marked(self):
        videos, audios = build_quality_options(SAMPLE, ffmpeg_available=True)
        self.assertEqual([o.key for o in videos], ["360", "720", "1080"])
        self.assertFalse(videos[0].is_best)
        self.assertTrue(videos[-1].is_best)
        self.assertEqual(videos[0].selector, "18")
        self.assertTrue(videos[-1].selector.startswith("136+"))
        self.assertIn("acodec^=mp4a", videos[-1].selector)
        self.assertTrue(videos[-1].needs_merge)
        self.assertIn("1080p Full HD", videos[-1].label)

    def test_video_prefers_h264_over_av1_at_same_height(self):
        info = {
            "duration": 60,
            "formats": [
                fmt("399", "mp4", 1080, "av01.0.08M.08", "none", 5000, 0, 200_000_000),
                fmt("137", "mp4", 1080, "avc1.640028", "none", 4000, 0, 150_000_000),
                fmt("140", "m4a", None, "none", "mp4a.40.2", 128, 128, 9_000_000),
            ],
        }
        videos, _ = build_quality_options(info, ffmpeg_available=True)
        self.assertEqual(len(videos), 1)
        self.assertTrue(videos[0].selector.startswith("137+"))
        self.assertIn("H.264", videos[0].detail)

    def test_audio_prefers_aac_over_opus_at_same_bitrate(self):
        info = {
            "duration": 60,
            "formats": [
                fmt("251", "webm", None, "none", "opus", 128, 128, 9_000_000),
                fmt("140", "m4a", None, "none", "mp4a.40.2", 128, 128, 9_000_000),
            ],
        }
        _, audios = build_quality_options(info, ffmpeg_available=True)
        self.assertEqual(len(audios), 1)
        self.assertEqual(audios[0].selector, "140")
        self.assertEqual(audios[0].ext, "m4a")

    def test_audio_options_sorted_and_marked(self):
        videos, audios = build_quality_options(SAMPLE, ffmpeg_available=True)
        self.assertEqual([o.key for o in audios], ["128", "192"])
        self.assertTrue(audios[-1].is_best)
        self.assertEqual(audios[0].ext, "m4a")
        self.assertFalse(audios[0].needs_ffmpeg)

    def test_no_ffmpeg_hides_unsupported_options(self):
        videos, audios = build_quality_options(SAMPLE, ffmpeg_available=False)
        self.assertEqual([o.key for o in videos], ["360", "720"])
        self.assertTrue(all(not o.needs_merge for o in videos))
        self.assertEqual([o.key for o in audios], ["128", "192"])

    def test_audio_only_platform(self):
        info = {"duration": 100, "formats": [fmt("orig", "mp3", None, "none", "mp3", 128, 128, 1_000_000)]}
        videos, audios = build_quality_options(info, ffmpeg_available=True)
        self.assertEqual(videos, [])
        self.assertEqual(len(audios), 1)
        self.assertEqual(audios[0].ext, "mp3")

    def test_empty_formats(self):
        self.assertEqual(build_quality_options({"formats": []}), ([], []))

    def test_facebook_legacy_source_format_is_offered(self):
        info = {
            "duration": 131,
            "formats": [
                {
                    "format_id": "sd",
                    "url": "https://video.fbid.example/source.mp4",
                    "ext": "mp4",
                    "vcodec": None,
                    "acodec": None,
                    "height": None,
                    "tbr": None,
                }
            ],
        }
        videos, audios = build_quality_options(info, ffmpeg_available=True)
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0].label, "المصدر")
        self.assertEqual(videos[0].selector, "sd")
        self.assertTrue(videos[0].is_best)
        self.assertEqual(len(audios), 1)
        self.assertEqual(audios[0].label, "صوت المصدر")
        self.assertEqual(audios[0].selector, "sd")
        self.assertTrue(audios[0].needs_ffmpeg)

    def test_direct_top_level_url_is_not_reported_as_no_formats(self):
        info = {"duration": 60, "url": "https://video.fbid.example/source.mp4", "ext": "mp4"}
        videos, audios = build_quality_options(info, ffmpeg_available=True)
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0].selector, "source")

    def test_human_size(self):
        self.assertEqual(human_size(1024), "1.0 KB")
        self.assertEqual(human_size(None), "")


if __name__ == "__main__":
    unittest.main()
