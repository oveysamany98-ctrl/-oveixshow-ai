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

    def test_worker_runs_mux_after_edl_when_narration_is_supplied(self):
        source = ast.get_source_segment(SERVER, function_node("process_one_media_task"))
        self.assertIn('payload.get("narration_media_id")', source)
        self.assertIn("mux_narration_and_subtitles", source)
        self.assertIn("intermediate_output_media_id", source)
        self.assertIn("intermediate_media_recovery_required", source)

    def test_mux_mixes_original_parisa_logo_audio_under_full_narration(self):
        source = ast.get_source_segment(SERVER, function_node("mux_narration_and_subtitles"))
        self.assertIn("video_has_audio", source)
        self.assertIn("[0:a:0]volume=0.35[brand]", source)
        self.assertIn("[1:a:0]volume=1.0[voice]", source)
        self.assertIn("amix=inputs=2:duration=first", source)
        self.assertIn("narration_plus_parisa_intro_and_logo_audio", source)

    def test_narration_must_be_silent_during_intro_to_avoid_double_voice(self):
        source = ast.get_source_segment(SERVER, function_node("process_one_media_task"))
        self.assertIn("silence during the intro/logo interval", source)

    def test_shorts_do_not_insert_brand_intro(self):
        source = ast.get_source_segment(SERVER, function_node("queue_daily_shorts_render"))
        self.assertNotIn('"purpose": "brand_intro"', source)
        self.assertIn('"target_aspect_ratio": "9:16"', source)


if __name__ == "__main__":
    unittest.main()
