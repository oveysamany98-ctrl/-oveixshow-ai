import unittest

import server


class HostContinuityInstructionTest(unittest.TestCase):
    def test_researcher_receives_canonical_host_specification(self):
        instructions = server.get_agent_instructions("researcher")
        self.assertIn("CANONICAL VIRTUAL HOST CONTINUITY SPECIFICATION", instructions)
        self.assertIn("irregular natural blinking", instructions.lower())
        self.assertIn("Permanent voice identity lock", instructions)
        self.assertIn("microphone", instructions.lower())
        self.assertIn("Parisa", instructions)
        self.assertIn("8.040-second", instructions)
        self.assertIn("LOGO_MOTION_8_04S", instructions)

    def test_video_producer_receives_canonical_host_specification(self):
        instructions = server.get_agent_instructions("video_producer")
        self.assertIn("CANONICAL VIRTUAL HOST CONTINUITY SPECIFICATION", instructions)
        self.assertIn("realistic skin", instructions.lower())
        self.assertIn("studio", instructions.lower())

    def test_other_agents_do_not_receive_host_spec_unnecessarily(self):
        instructions = server.get_agent_instructions("seo_thumbnail")
        self.assertNotIn("CANONICAL VIRTUAL HOST CONTINUITY SPECIFICATION", instructions)


if __name__ == "__main__":
    unittest.main()
