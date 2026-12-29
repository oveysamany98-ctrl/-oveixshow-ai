import unittest

from media_quality_control import (
    MediaQualityError,
    validate_audio_levels,
    validate_black_frame_diagnostics,
    validate_probe_report,
)


def report():
    return {
        "format": {"duration": "12.0", "size": "250000"},
        "streams": [
            {"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p",
             "width": 1280, "height": 720, "avg_frame_rate": "30/1", "duration": "12.0"},
            {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000",
             "channels": 2, "duration": "12.0"},
        ],
    }


class FinalMediaQualityTests(unittest.TestCase):
    def test_accepts_healthy_landscape_mp4_with_burned_in_subtitles_only(self):
        result = validate_probe_report(report(), expected_width=1280, expected_height=720,
                                        subtitles_required=True, expected_duration=12.0)
        self.assertEqual(result["video_codec"], "h264")
        self.assertIsNone(result["subtitle_codec"])
        self.assertEqual(result["subtitle_mode"], "burned_in_only")
        self.assertEqual(result["fps"], 30.0)

    def test_rejects_embedded_subtitle_track_even_when_burned_in_captions_are_required(self):
        item = report()
        item["streams"].append({"codec_type": "subtitle", "codec_name": "mov_text"})
        with self.assertRaisesRegex(MediaQualityError, "burned into video frames"):
            validate_probe_report(item, expected_width=1280, expected_height=720,
                                  subtitles_required=True)

    def test_accepts_portrait_output_without_subtitles_when_disabled(self):
        item = report()
        item["streams"][0]["width"] = 1080
        item["streams"][0]["height"] = 1920
        item["streams"].pop()
        result = validate_probe_report(item, expected_width=1080, expected_height=1920,
                                        subtitles_required=False)
        self.assertEqual(result["height"], 1920)
        self.assertIsNone(result["subtitle_codec"])
        self.assertEqual(result["subtitle_mode"], "none")

    def test_rejects_missing_streams_bad_codecs_and_wrong_dimensions(self):
        cases = []
        missing_audio = report()
        missing_audio["streams"] = [s for s in missing_audio["streams"] if s["codec_type"] != "audio"]
        cases.append(missing_audio)
        bad_video = report()
        bad_video["streams"][0]["codec_name"] = "mpeg4"
        cases.append(bad_video)
        unexpected_subtitle = report()
        unexpected_subtitle["streams"].append({"codec_type": "subtitle", "codec_name": "mov_text"})
        cases.append(unexpected_subtitle)
        for item in cases:
            with self.subTest(item=item):
                with self.assertRaises(MediaQualityError):
                    validate_probe_report(item, expected_width=1280, expected_height=720,
                                           subtitles_required=True)

    def test_accepts_normal_aac_encoder_padding(self):
        item = report()
        item["format"]["duration"] = "12.021"
        item["streams"][1]["duration"] = "12.021"
        result = validate_probe_report(
            item, expected_width=1280, expected_height=720,
            subtitles_required=True, expected_duration=12.0,
        )
        self.assertEqual(result["duration_seconds"], 12.021)

    def test_rejects_duration_drift_and_too_low_frame_rate(self):
        item = report()
        item["streams"][1]["duration"] = "10.0"
        with self.assertRaises(MediaQualityError):
            validate_probe_report(item, expected_width=1280, expected_height=720,
                                  subtitles_required=True)
        item = report()
        item["streams"][0]["avg_frame_rate"] = "10/1"
        with self.assertRaises(MediaQualityError):
            validate_probe_report(item, expected_width=1280, expected_height=720,
                                  subtitles_required=True)

    def test_rejects_silent_or_clipping_audio(self):
        with self.assertRaises(MediaQualityError):
            validate_audio_levels("mean_volume: -inf dB\nmax_volume: -inf dB")
        with self.assertRaises(MediaQualityError):
            validate_audio_levels("mean_volume: -20.0 dB\nmax_volume: 0.0 dB")
        result = validate_audio_levels("mean_volume: -24.0 dB\nmax_volume: -1.2 dB")
        self.assertEqual(result["peak_dbfs"], -1.2)

    def test_rejects_mostly_black_video_but_allows_short_fade(self):
        self.assertLess(validate_black_frame_diagnostics(
            "black_start:0 black_end:1.0", 12.0)["black_fraction"], 0.1)
        with self.assertRaises(MediaQualityError):
            validate_black_frame_diagnostics(
                "black_start:0 black_end:11.5", 12.0)

if __name__ == "__main__":
    unittest.main()
