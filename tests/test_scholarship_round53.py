"""Round 53: opt-in progress lines on stderr for a live progress bar."""
import io
import unittest
from contextlib import redirect_stderr
from unittest import mock

from scholarship_agent.store import progress


class TestProgress(unittest.TestCase):
    def test_progress_only_when_asked(self):
        buf = io.StringIO()
        with redirect_stderr(buf), mock.patch.dict("os.environ", {"SCHOLAR_PROGRESS": ""}):
            progress(1, 4, "CA")
        self.assertEqual(buf.getvalue(), "")
        with redirect_stderr(buf), mock.patch.dict("os.environ", {"SCHOLAR_PROGRESS": "1"}):
            progress(1, 4, "CA")
        self.assertEqual(buf.getvalue(), "progress 1/4 CA\n")


if __name__ == "__main__":
    unittest.main()
