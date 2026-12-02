"""Regression tests for the semantic task-boards-ops routing contract."""
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"


class TaskBoardsOpsRoutingTests(unittest.TestCase):
    def test_semantic_role_uses_the_local_helper_not_mcp_discovery(self):
        text = SKILL.read_text()

        self.assertIn("When the current prompt already assigns the semantic `task-boards-ops` role", text)
        self.assertRegex(text, r"first operational\s+action is to read")
        self.assertIn("Before resolving, inspecting, selecting, or testing anything", text)
        self.assertRegex(text, r"[Rr]ead \[references/commands\.md\]\(references/commands\.md\)")
        self.assertRegex(text, r"Do not use\s+`ALL_TOOLS` or the absence of an Azure MCP tool")
        self.assertIn("`sh \"$HELPER\"`", text)

    def test_cursor_uses_composer_2_5_without_effort(self):
        text = SKILL.read_text()

        self.assertIn("On Cursor", text)
        self.assertIn("use `composer2.5`", text)
        self.assertIn("reasoning-effort setting, so leave effort unset", text)

    def test_antigravity_uses_gemini_4_hydrogen_low_or_flash_lite(self):
        text = SKILL.read_text()

        self.assertIn("On Antigravity", text)
        self.assertIn("Gemini 4 Hydrogen Low", text)
        self.assertIn("flash_lite", text)


if __name__ == "__main__":
    unittest.main()
