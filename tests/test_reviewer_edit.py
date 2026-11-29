# ABOUTME: Tests that the reviewer edit check accepts only the session project's own STATUS and JOURNAL records.
# ABOUTME: A same-named file elsewhere, or an edit with no project to compare with, is reported.
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tracker"))
import trail  # noqa: E402


class ReviewerEditTests(unittest.TestCase):
    def data(self, path, cwd):
        role = next(k for k, v in trail.KIT_ROLES["claude"].items() if v == "reviewer")
        return {"agent_type": role, "tool_name": sorted(trail.EDIT_TOOLS)[0], "tool_input": {"file_path": path}, "cwd": cwd}

    def test_no_project_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNotNone(trail.reviewer_edit_problem("claude", self.data("STATUS.md", d), None))

    def test_same_name_outside_the_project_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "proj"
            (root / "docs").mkdir(parents=True)
            other = Path(d) / "elsewhere" / "STATUS.md"
            other.parent.mkdir()
            self.assertIsNotNone(trail.reviewer_edit_problem("claude", self.data(str(other), d), str(root)))

    def test_the_project_journal_is_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "proj"
            (root / "docs").mkdir(parents=True)
            journal = trail.record_path(str(root), "JOURNAL.md")
            self.assertIsNone(trail.reviewer_edit_problem("claude", self.data(journal, str(root)), str(root)))


if __name__ == "__main__":
    unittest.main()
