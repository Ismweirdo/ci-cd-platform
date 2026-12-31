import unittest
from pathlib import Path


class PlatformTests(unittest.TestCase):
    def test_entrypoints(self):
        for flow in ("python-ci", "java-ci", "frontend-ci", "docker-deploy"):
            body = Path(f".github/workflows/{flow}.yml").read_text()
            self.assertIn("workflow_call:", body)
            self.assertNotIn("pull_request_target:", body)
            self.assertNotIn("secrets: inherit", body)
