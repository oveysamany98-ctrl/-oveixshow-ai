import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = (ROOT / "server.py").read_text(encoding="utf-8")
TREE = ast.parse(SERVER)


def function_node(name):
    return next(
        node for node in TREE.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
    )


class ParisaAudioPipelineTests(unittest.TestCase):
    def test_long_form_queue_accepts_optional_narration_and_subtitles(self):
        node = function_node("queue_edit_render")
        names = {arg.arg for arg in node.args.args}
        self.assertTrue({"narration_media_id", "subtitle_media_id"} <= names)
        source = ast.get_source_segment(SERVER, node)
        self.assertIn("startswith(\"audio/\")", source)
        self.assertIn("invalid_subtitles", source)
        self.assertIn("narration_media_id", source)
        self.assertIn("subtitle_media_id", source)

    def test_edl_queue_computes_required_parisa_logo_silence_window(self):
        source = ast.get_source_segment(SERVER, function_node("queue_edit_render"))
        self.assertIn("required_opening_silence_seconds", source)
        self.assertIn('"required_silence_seconds": required_silence_seconds', source)

    def test_worker_passes_required_silence_window_into_mux(self):
        source = ast.get_source_segment(SERVER, function_node("process_media_task"))
        self.assertIn('payload.get("required_silence_seconds", 0)', source)
        self.assertIn('payload.get("required_silence_intervals", [])', source)

    def test_mux_runs_silencedetect_and_rejects_duplicate_intro_narration(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("silencedetect=noise=-35dB", source)
        self.assertIn("narration_presenter_audio_overlap", source)
        self.assertIn("narration_has_required_silence_intervals", source)

    def test_worker_runs_mux_after_edl_when_narration_is_supplied(self):
        source = ast.get_source_segment(SERVER, function_node("process_media_task"))
        self.assertIn('payload.get("narration_media_id")', source)
        self.assertIn("mux_narration_and_subtitles", source)
        self.assertIn("intermediate_output_media_id", source)
        self.assertIn("intermediate_media_recovery_required", source)

    def test_mux_mixes_logo_motion_audio_under_full_parisa_narration(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("video_has_audio", source)
        self.assertIn("[0:a:0]volume=0.35[brand]", source)
        self.assertIn("[1:a:0]volume=1.0[voice]", source)
        self.assertIn("amix=inputs=2:duration=first", source)
        render_source = ast.get_source_segment(SERVER, function_node("render_edit_video_from_media"))
        self.assertIn("parisa_speech_from_narration; logo_motion_source_audio; presenter_video_audio_muted", render_source)

    def test_mux_accepts_srt_and_webvtt_and_validates_timestamps(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn('subtitle_name.endswith(".vtt")', source)
        self.assertIn('subtitle_type in {"text/vtt", "application/vtt"}', source)
        self.assertIn('subtitle_path = work / f"captions{subtitle_suffix}"', source)
        self.assertIn("parse_subtitle_timestamps", source)
        self.assertIn("invalid_subtitle_timing", source)

    def test_mux_is_scoped_to_configured_telegram_owner(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn('FROM telegram_owner WHERE singleton=TRUE', source)
        self.assertIn("configured_owner", source)

    def test_narration_must_be_silent_during_logo_to_avoid_double_audio(self):
        source = ast.get_source_segment(SERVER, function_node("process_media_task"))
        self.assertIn("required_silence_intervals", source)
        self.assertIn("silence_intervals", source)

    def test_phone_upload_accepts_webvtt_subtitles(self):
        self.assertIn(".vtt", SERVER)
        self.assertIn("SRT/WebVTT", SERVER)
        self.assertIn("شناسه_SRT_یا_VTT", SERVER)

    def test_long_form_queue_accepts_script_text_for_automatic_parisa_tts(self):
        node = function_node("queue_edit_render")
        names = {arg.arg for arg in node.args.args}
        self.assertIn("narration_text", names)
        source = ast.get_source_segment(SERVER, node)
        self.assertIn("split_spoken_persian_script", source)
        self.assertIn('"narration_text": narration_text', source)

    def test_worker_generates_registers_and_muxes_parisa_tts_before_completion(self):
        source = ast.get_source_segment(SERVER, function_node("process_media_task"))
        self.assertIn("generate_and_register_parisa_narration", source)
        self.assertIn('payload["narration_text"]', source)
        self.assertIn("mux_narration_and_subtitles", source)
        helper = ast.get_source_segment(SERVER, function_node("generate_and_register_parisa_narration"))
        self.assertIn("compose_parisa_narration", helper)
        self.assertIn('ContentType": "audio/wav"', helper)
        self.assertIn("media_objects", helper)

    def test_narration_metadata_does_not_claim_unapproved_voice_profile(self):
        helper = ast.get_source_segment(SERVER, function_node("generate_and_register_parisa_narration"))
        self.assertIn('os.environ.get("PARISA_TTS_NORMALIZATION", "baseline")', helper)
        self.assertNotIn("approved brand_v_override profile", helper)

    def test_telegram_draft_render_uses_linked_spoken_script(self):
        source = SERVER
        self.assertIn("extract_spoken_persian_script", source)
        self.assertIn("storyboard_script_id", source)
        self.assertIn("narration_text=narration_text", source)
        self.assertIn("PARISA_MAIN_BEGIN", source)

    def test_worker_muxes_generated_persian_srt_when_no_manual_subtitle_is_supplied(self):
        helper = ast.get_source_segment(SERVER, function_node("generate_and_register_parisa_narration"))
        self.assertIn("build_parisa_srt", helper)
        self.assertIn('"application/x-subrip"', helper)
        self.assertIn('"subtitle_media_id"', helper)
        worker = ast.get_source_segment(SERVER, function_node("process_media_task"))
        self.assertIn('narration_meta["subtitle_media_id"]', worker)
        self.assertIn('if not subtitle_id', worker)
        self.assertIn("mux_narration_and_subtitles", worker)

    def test_mux_burns_persian_captions_without_duplicate_selectable_track(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("find_persian_font_dir", source)
        self.assertIn("build_persian_subtitle_filter", source)
        self.assertIn('"-vf", caption_filter', source)
        self.assertIn('"libx264"', source)
        self.assertIn('"-sn"', source)
        self.assertIn("burned_in_only_no_embedded_track", source)
        self.assertIn("persian_caption_burnin_unavailable", source)

    def test_background_music_is_optional_and_rights_gated(self):
        source = ast.get_source_segment(SERVER, function_node("queue_edit_render"))
        self.assertIn("background_music_media_id", source)
        self.assertIn("music_rights_not_verified", source)
        self.assertIn("media_music_rights", source)
        worker = ast.get_source_segment(SERVER, function_node("process_media_task"))
        self.assertIn('payload.get("background_music_media_id", 0)', worker)
        mux = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("build_ducked_music_filter", mux)
        self.assertIn("music_rights_not_verified", mux)

    def test_music_rights_registration_is_owner_scoped(self):
        source = ast.get_source_segment(SERVER, function_node("register_background_music_rights"))
        self.assertIn("telegram_owner WHERE singleton=TRUE", source)
        self.assertIn("validate_music_rights", source)
        self.assertIn("monetized_youtube", source)

    def test_final_mp4_quality_gate_runs_before_storage_upload(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("ffprobe", source)
        self.assertIn("validate_probe_report", source)
        self.assertIn("validate_audio_levels", source)
        self.assertIn("validate_black_frame_diagnostics", source)
        self.assertIn("full video/audio decode", source)
        self.assertLess(source.index("validate_probe_report"), source.index("storage.upload_file"))

    def test_persian_subtitle_burnin_does_not_depend_on_background_music(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("if subtitle_path:", source)
        self.assertIn('command.extend(["-vf", caption_filter])', source)
        self.assertIn('"background_music": "mixed_and_ducked" if music_id else "disabled"', source)
        self.assertIn("alimiter=limit=0.95", source)

    def test_shorts_do_not_insert_brand_intro(self):
        planner = (ROOT / "shorts_planner.py").read_text(encoding="utf-8")
        self.assertIn('"target_aspect_ratio": "9:16"', planner)
        self.assertNotIn('"purpose": "brand_intro"', planner)


if __name__ == "__main__":
    unittest.main()
