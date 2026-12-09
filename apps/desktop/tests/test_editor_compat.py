"""Editor compatibility: codec detection and rewrite command construction."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app.core.editor_compat import (  # noqa: E402
    build_compat_command,
    ensure_editor_compatible,
    is_editor_compatible,
    probe_media,
)


class Completed:
    def __init__(self, payload, returncode=0):
        self.returncode = returncode
        self.stdout = payload
        self.stderr = ""


class EditorCompatTests(unittest.TestCase):
    def test_h264_aac_is_compatible(self):
        self.assertTrue(
            is_editor_compatible(
                {"has_video": True, "video_codec": "h264", "has_audio": True, "audio_codec": "aac"}
            )
        )

    def test_h264_without_audio_is_compatible(self):
        self.assertTrue(
            is_editor_compatible(
                {"has_video": True, "video_codec": "h264", "has_audio": False, "audio_codec": ""}
            )
        )

    def test_audio_only_file_is_left_alone(self):
        self.assertTrue(
            is_editor_compatible(
                {"has_video": False, "video_codec": "", "has_audio": True, "audio_codec": "opus"}
            )
        )

    def test_vp9_opus_is_not_compatible(self):
        self.assertFalse(
            is_editor_compatible(
                {"has_video": True, "video_codec": "vp9", "has_audio": True, "audio_codec": "opus"}
            )
        )

    def test_h264_opus_is_not_compatible(self):
        self.assertFalse(
            is_editor_compatible(
                {"has_video": True, "video_codec": "h264", "has_audio": True, "audio_codec": "opus"}
            )
        )

    def test_command_copies_compatible_streams(self):
        command = build_compat_command(
            "ffmpeg.exe",
            "in.mp4",
            "out.mp4",
            {"video_codec": "h264", "audio_codec": "aac", "has_video": True, "has_audio": True},
        )
        self.assertIn("-c:v", command)
        self.assertEqual(command[command.index("-c:v") + 1], "copy")
        self.assertEqual(command[command.index("-c:a") + 1], "copy")
        self.assertIn("+faststart", command)

    def test_command_transcodes_incompatible_streams(self):
        command = build_compat_command(
            "ffmpeg.exe",
            "in.webm",
            "out.mp4",
            {"video_codec": "vp9", "audio_codec": "opus", "has_video": True, "has_audio": True},
        )
        self.assertEqual(command[command.index("-c:v") + 1], "libx264")
        self.assertIn("yuv420p", command)
        self.assertEqual(command[command.index("-c:a") + 1], "aac")

    def test_command_without_audio_disables_audio(self):
        command = build_compat_command(
            "ffmpeg.exe",
            "in.mp4",
            "out.mp4",
            {"video_codec": "h264", "audio_codec": "", "has_video": True, "has_audio": False},
        )
        self.assertIn("-an", command)
        self.assertNotIn("-c:a", command)

    def test_probe_skips_attached_cover_art(self):
        payload = json.dumps(
            {
                "streams": [
                    {"codec_type": "video", "codec_name": "mjpeg", "disposition": {"attached_pic": 1}},
                    {"codec_type": "audio", "codec_name": "opus"},
                ]
            }
        )
        with mock.patch("app.core.editor_compat.subprocess.run", return_value=Completed(payload)):
            probe = probe_media("song.opus", ffprobe="ffprobe.exe")
        self.assertFalse(probe["has_video"])
        self.assertTrue(probe["has_audio"])
        self.assertEqual(probe["audio_codec"], "opus")

    def test_compatible_file_is_returned_untouched(self):
        handle = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        handle.write(b"data")
        handle.close()
        try:
            with mock.patch(
                "app.core.editor_compat.probe_media",
                return_value={
                    "has_video": True,
                    "video_codec": "h264",
                    "has_audio": True,
                    "audio_codec": "aac",
                },
            ):
                result = ensure_editor_compatible(
                    handle.name, ffmpeg="ffmpeg.exe", ffprobe="ffprobe.exe"
                )
            self.assertEqual(result, handle.name)
        finally:
            Path(handle.name).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
