import tempfile
import unittest
import subprocess

import imageio_ffmpeg
from pathlib import Path
from unittest.mock import patch
from edit_renderer import (
    EditRenderError,
    build_concat_command,
    build_segment_command,
    render_edit_plan,
    _verify_rendered_output,
    validate_edit_plan_structure,
)


class EditRendererCommandTests(unittest.TestCase):
    def test_preflight_accepts_valid_main_content_plan(self):
        validate_edit_plan_structure({
            "target_aspect_ratio": "9:16",
            "segments": [{"clip_index": 0, "start_seconds": 0, "end_seconds": 3}],
        }, 1)

    def test_preflight_accepts_daily_short_highlight_plan(self):
        validate_edit_plan_structure({
            "target_aspect_ratio": "9:16",
            "segments": [{
                "clip_index": 0,
                "start_seconds": 12.5,
                "end_seconds": 32.5,
                "purpose": "short_highlight",
            }],
        }, 1)

    def test_short_highlight_is_rejected_for_landscape_long_form(self):
        with self.assertRaisesRegex(EditRenderError, "only in 9:16"):
            validate_edit_plan_structure({
                "target_aspect_ratio": "16:9",
                "segments": [{
                    "clip_index": 0,
                    "start_seconds": 0,
                    "end_seconds": 20,
                    "purpose": "short_highlight",
                }],
            }, 1)

    def test_preflight_rejects_non_finite_timing_and_unknown_purpose(self):
        for segment in (
            {"clip_index": 0, "start_seconds": float("nan"), "end_seconds": 3},
            {"clip_index": 0, "start_seconds": 0, "end_seconds": float("inf")},
            {"clip_index": 0, "start_seconds": 0, "end_seconds": 3, "purpose": "unapproved"},
        ):
            with self.subTest(segment=segment):
                with self.assertRaises(EditRenderError):
                    validate_edit_plan_structure({
                        "target_aspect_ratio": "16:9", "segments": [segment]
                    }, 1)

    def test_accepts_outro_only_as_last_landscape_segment(self):
        plan = {"target_aspect_ratio": "16:9", "segments": [
            {"purpose": "parisa_on_screen_intro", "clip_index": 0, "start_seconds": 0, "end_seconds": 2},
            {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
            {"purpose": "main_content", "clip_index": 1, "start_seconds": 0, "end_seconds": 8},
            {"purpose": "parisa_on_screen_outro", "clip_index": 2, "start_seconds": 0, "end_seconds": 3},
        ]}
        validate_edit_plan_structure(plan, 3)
        invalid = {"target_aspect_ratio": "16:9", "segments": plan["segments"][:-1] + [
            plan["segments"][-1], {"purpose": "main_content", "clip_index": 1, "start_seconds": 8, "end_seconds": 9}
        ]}
        with self.assertRaisesRegex(EditRenderError, "final segment"):
            validate_edit_plan_structure(invalid, 3)

    def test_every_landscape_long_form_plan_requires_parisa_and_logo(self):
        with self.assertRaisesRegex(EditRenderError, "must begin with Parisa"):
            validate_edit_plan_structure({
                "target_aspect_ratio": "16:9",
                "segments": [{"clip_index": 0, "start_seconds": 0, "end_seconds": 3}],
            }, 1)

    def test_preflight_requires_logo_after_any_parisa_intro(self):
        for segments in (
            [{"purpose": "parisa_on_screen_intro", "clip_index": 0, "start_seconds": 0, "end_seconds": 3}],
            [
                {"clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                {"purpose": "parisa_voice_intro", "clip_index": 0, "start_seconds": 2, "end_seconds": 4},
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
            ],
        ):
            with self.subTest(segments=segments):
                with self.assertRaisesRegex(EditRenderError, "Parisa"):
                    validate_edit_plan_structure(
                        {"target_aspect_ratio": "16:9", "segments": segments}, 1
                    )

    def test_preflight_requires_parisa_intro_before_brand_motion(self):
        valid = {"target_aspect_ratio": "16:9", "segments": [
            {"purpose": "parisa_voice_intro", "clip_index": 0, "start_seconds": 0, "end_seconds": 2},
            {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
            {"clip_index": 0, "start_seconds": 2, "end_seconds": 5},
        ]}
        validate_edit_plan_structure(valid, 1)
        invalid = {"target_aspect_ratio": "16:9", "segments": [
            {"clip_index": 0, "start_seconds": 0, "end_seconds": 2},
            {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
        ]}
        with self.assertRaisesRegex(EditRenderError, "immediately preceding Parisa"):
            validate_edit_plan_structure(invalid, 1)

    def test_on_screen_outro_video_audio_is_muted_for_separate_narration(self):
        command = build_segment_command("ffmpeg", "in.mp4", "out.mp4", 0, 3, "16:9")
        self.assertIn("anullsrc=channel_layout=stereo:sample_rate=48000", command)
        self.assertNotIn("0:a:0", command)

    def test_landscape_segment_is_bounded_and_normalized(self):
        cmd = build_segment_command("ffmpeg", "/tmp/in.mp4", "/tmp/out.mp4", 2, 7.5, "16:9")
        joined = " ".join(cmd)
        self.assertIn("1280:720", joined)
        self.assertIn("anullsrc=channel_layout=stereo:sample_rate=48000", cmd)
        self.assertIn("-map", cmd)
        self.assertIn("1:a:0", cmd)
        self.assertIn("5.500", cmd)

    def test_portrait_segment_uses_short_resolution_without_black_bars_or_hard_crop(self):
        cmd = build_segment_command("ffmpeg", "in.mp4", "out.mp4", 0, 3, "9:16")
        joined = " ".join(cmd)
        self.assertIn("720:1280", joined)
        self.assertIn("boxblur=12:6", joined)
        self.assertIn("overlay=(W-w)/2:(H-h)/2", joined)
        self.assertIn("force_original_aspect_ratio=decrease", joined)
        self.assertIn("-filter_complex", cmd)
        self.assertNotIn("-vf", cmd)


    def test_parisa_intro_and_logo_motion_preserve_original_audio(self):
        cmd = build_segment_command(
            "ffmpeg", "intro.mp4", "out.mp4", 0, 3, "16:9",
            preserve_audio=True,
        )
        self.assertIn("0:a:0", cmd)
        self.assertIn("-c:a", cmd)
        self.assertIn("48000", cmd)
        self.assertNotIn("anullsrc=channel_layout=stereo:sample_rate=48000", cmd)

    def test_short_highlight_preserves_original_audio(self):
        cmd = build_segment_command(
            "ffmpeg", "highlight.mp4", "short.mp4", 12, 32, "9:16",
            preserve_audio=True,
        )
        self.assertIn("0:a:0", cmd)
        self.assertNotIn("anullsrc=channel_layout=stereo:sample_rate=48000", cmd)
        self.assertIn("720:1280", " ".join(cmd))

    def test_short_highlight_render_retains_real_source_audio(self):
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source_with_audio.mp4"
            plan = {"target_aspect_ratio": "9:16", "segments": [{
                "clip_index": 0, "start_seconds": 0.5, "end_seconds": 2.5,
                "purpose": "short_highlight",
            }]}
            generated = subprocess.run([
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", str(source),
            ], capture_output=True, text=True, timeout=90, check=False)
            self.assertEqual(generated.returncode, 0, generated.stderr[-1000:])
            result = render_edit_plan(ffmpeg, [str(source)], [4.0], plan, work)
            inspected = subprocess.run([
                ffmpeg, "-hide_banner", "-i", result["output_path"], "-f", "null", "-",
            ], capture_output=True, text=True, timeout=90, check=False)
            self.assertIn("Audio: aac", inspected.stderr or "")
            self.assertEqual(result["resolution"], "720x1280")

    def test_rejects_invalid_timing_and_ratio(self):
        with self.assertRaises(EditRenderError):
            build_segment_command("ffmpeg", "in.mp4", "out.mp4", 4, 4, "16:9")
        with self.assertRaises(EditRenderError):
            build_segment_command("ffmpeg", "in.mp4", "out.mp4", 0, 2, "4:3")

    def test_concat_uses_stream_copy_and_keeps_normalized_audio(self):
        cmd = build_concat_command("ffmpeg", "list.txt", "out.mp4")
        self.assertIn("copy", cmd)
        self.assertIn("0:a:0", cmd)
        self.assertNotIn("-an", cmd)

    def test_brand_intro_requires_approved_asset_and_exact_duration(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            source.write_bytes(b"source")
            plan = {"target_aspect_ratio": "16:9", "segments": [
                {"clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04}
            ]}
            with self.assertRaises(EditRenderError):
                render_edit_plan("ffmpeg", [str(source)], [12], plan, work)
            logo = Path(work) / "logo.mp4"
            logo.write_bytes(b"logo")
            bad_plan = {"target_aspect_ratio": "16:9", "segments": [
                {"clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 9.0}
            ]}
            with self.assertRaises(EditRenderError):
                render_edit_plan("ffmpeg", [str(source)], [12], bad_plan, work, brand_intro_path=str(logo))

    def test_brand_intro_is_rejected_for_shorts_or_before_host_intro(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            logo = Path(work) / "logo.mp4"
            source.write_bytes(b"source")
            logo.write_bytes(b"logo")
            for aspect, segments in (
                ("9:16", [
                    {"clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                    {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
                ]),
                ("16:9", [
                    {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
                    {"clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                ]),
            ):
                with self.subTest(aspect=aspect):
                    with self.assertRaises(EditRenderError):
                        render_edit_plan(
                            "ffmpeg", [str(source)], [12],
                            {"target_aspect_ratio": aspect, "segments": segments},
                            work, brand_intro_path=str(logo))


    def test_brand_intro_requires_parisa_intro_segment_immediately_before_it(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            logo = Path(work) / "logo.mp4"
            source.write_bytes(b"source")
            logo.write_bytes(b"logo")
            for intro_purpose in ("main_content", "parisa_on_screen_intro", "parisa_voice_intro"):
                plan = {"target_aspect_ratio": "16:9", "segments": [
                    {"purpose": intro_purpose, "clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                    {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
                ]}
                with self.subTest(intro_purpose=intro_purpose):
                    if intro_purpose == "main_content":
                        with self.assertRaisesRegex(EditRenderError, "requires an immediately preceding Parisa"):
                            render_edit_plan("ffmpeg", [str(source)], [12], plan, work, brand_intro_path=str(logo))
                    else:
                        def fake_run(command, **kwargs):
                            Path(command[-1]).write_bytes(b"rendered")
                            return type("Result", (), {"returncode": 0, "stderr": ""})()
                        with patch("edit_renderer.subprocess.run", side_effect=fake_run), patch("edit_renderer._verify_rendered_output"):
                            result = render_edit_plan("ffmpeg", [str(source)], [12], plan, work, brand_intro_path=str(logo))
                        self.assertEqual(result["brand_intro_count"], 1)

    def test_renderer_rejects_unknown_clip_before_ffmpeg(self):
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaises(EditRenderError):
                render_edit_plan("ffmpeg", ["source.mp4"], [3], {
                    "target_aspect_ratio": "16:9",
                    "segments": [{"clip_index": 2, "start_seconds": 0, "end_seconds": 2}]
                }, work)

    def test_renderer_rejects_segment_beyond_verified_source_duration(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            source.write_bytes(b"source")
            with self.assertRaises(EditRenderError):
                render_edit_plan("ffmpeg", [str(source)], [4], {
                    "target_aspect_ratio": "16:9",
                    "segments": [{"clip_index": 0, "start_seconds": 1, "end_seconds": 5}]
                }, work)

    def test_renderer_renders_brand_intro_as_separate_asset(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            logo = Path(work) / "logo.mp4"
            source.write_bytes(b"source")
            logo.write_bytes(b"logo")
            plan = {"target_aspect_ratio": "16:9", "segments": [
                {"purpose": "parisa_on_screen_intro", "clip_index": 0, "start_seconds": 0, "end_seconds": 2},
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
                {"clip_index": 0, "start_seconds": 5, "end_seconds": 7},
            ]}
            def fake_run(command, **kwargs):
                Path(command[-1]).write_bytes(b"rendered")
                return type("Result", (), {"returncode": 0, "stderr": ""})()
            with patch("edit_renderer.subprocess.run", side_effect=fake_run), patch("edit_renderer._verify_rendered_output"):
                result = render_edit_plan("ffmpeg", [str(source)], [12], plan, work, brand_intro_path=str(logo))
            self.assertEqual(result["segment_count"], 3)
            self.assertEqual(result["brand_intro_count"], 1)
            self.assertEqual(result["duration_seconds"], 12.04)
            self.assertEqual(result["source_clip_count"], 1)

    def test_renderer_builds_output_for_valid_plan(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            source.write_bytes(b"source")

            def fake_run(command, **kwargs):
                Path(command[-1]).write_bytes(b"rendered")
                return type("Result", (), {"returncode": 0, "stderr": ""})()

            plan = {"target_aspect_ratio": "9:16", "segments": [
                {"clip_index": 0, "start_seconds": 1, "end_seconds": 3},
                {"clip_index": 0, "start_seconds": 5, "end_seconds": 7},
            ]}
            with patch("edit_renderer.subprocess.run", side_effect=fake_run), patch("edit_renderer._verify_rendered_output"):
                result = render_edit_plan("ffmpeg", [str(source)], [12], plan, work)
            self.assertEqual(result["segment_count"], 2)
            self.assertEqual(result["duration_seconds"], 4)
            self.assertEqual(result["resolution"], "720x1280")
            self.assertTrue(Path(result["output_path"]).is_file())


    def test_branded_long_form_render_keeps_intro_logo_audio_and_silent_main_content(self):
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source.mp4"
            logo = Path(work) / "logo.mp4"
            plan = {"target_aspect_ratio": "16:9", "segments": [
                {"purpose": "parisa_voice_intro", "clip_index": 0,
                 "start_seconds": 0, "end_seconds": 2},
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
                {"purpose": "main_content", "clip_index": 0,
                 "start_seconds": 3, "end_seconds": 5},
            ]}
            for path, duration, frequency in (
                (source, 6, 440), (logo, 8.04, 660)
            ):
                generated = subprocess.run([
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25",
                    "-f", "lavfi", "-i",
                    f"sine=frequency={frequency}:sample_rate=48000",
                    "-t", str(duration), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(path),
                ], capture_output=True, text=True, timeout=120, check=False)
                self.assertEqual(generated.returncode, 0, generated.stderr[-1000:])
            result = render_edit_plan(
                ffmpeg, [str(source)], [6], plan, work,
                brand_intro_path=str(logo),
            )
            self.assertEqual(result["resolution"], "1280x720")
            self.assertAlmostEqual(result["duration_seconds"], 12.04, places=2)
            inspected = subprocess.run([
                ffmpeg, "-hide_banner", "-i", result["output_path"],
                "-f", "null", "-",
            ], capture_output=True, text=True, timeout=120, check=False)
            self.assertEqual(inspected.returncode, 0, inspected.stderr[-1000:])
            self.assertIn("Video: h264", inspected.stderr or "")
            self.assertIn("Audio: aac", inspected.stderr or "")

    def test_final_output_verification_rejects_corrupt_or_wrong_geometry_media(self):
        valid_diagnostic = (
            "Duration: 00:00:04.00, start: 0.000000\n"
            "Stream #0:0: Video: h264, yuv420p, 720x1280\n"
            "Stream #0:1: Audio: aac, 48000 Hz"
        )
        with patch("edit_renderer.subprocess.run", return_value=type(
            "Result", (), {"returncode": 0, "stderr": valid_diagnostic}
        )()):
            _verify_rendered_output("ffmpeg", Path("rendered.mp4"), 4.0, "9:16")
        wrong_geometry = valid_diagnostic.replace("720x1280", "1280x720")
        with patch("edit_renderer.subprocess.run", return_value=type(
            "Result", (), {"returncode": 0, "stderr": wrong_geometry}
        )()):
            with self.assertRaisesRegex(EditRenderError, "resolution mismatch"):
                _verify_rendered_output("ffmpeg", Path("rendered.mp4"), 4.0, "9:16")
        with patch("edit_renderer.subprocess.run", return_value=type(
            "Result", (), {"returncode": 1, "stderr": "Invalid data found"}
        )()):
            with self.assertRaisesRegex(EditRenderError, "decode check"):
                _verify_rendered_output("ffmpeg", Path("rendered.mp4"), 4.0, "9:16")

    def test_camera_motion_presets_add_bounded_zoompan(self):
        push = build_segment_command(
            "ffmpeg", "in.mp4", "push.mp4", 0, 4, "16:9",
            camera_motion="slow_push_in")
        pull = build_segment_command(
            "ffmpeg", "in.mp4", "pull.mp4", 0, 4, "9:16",
            camera_motion="slow_pull_out")
        self.assertIn("zoompan=z='min(zoom+0.00045,1.045)'", " ".join(push))
        self.assertIn("s=1280x720:fps=30", " ".join(push))
        self.assertIn("if(eq(on,1),1.045,max(1.0,zoom-0.00045))", " ".join(pull))
        self.assertIn("s=720x1280:fps=30", " ".join(pull))

    def test_camera_motion_rejects_unknown_preset(self):
        with self.assertRaisesRegex(EditRenderError, "camera motion"):
            build_segment_command(
                "ffmpeg", "in.mp4", "out.mp4", 0, 2, "16:9",
                camera_motion="wild_zoom")



if __name__ == "__main__":
    unittest.main()
