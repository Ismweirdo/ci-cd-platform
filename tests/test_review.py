import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from review import review as r

FILES = [{"filename": "src/main.py", "patch": "@@ -3,2 +3,2 @@\n context\n-old\n+new"}]
ROW = dict(file=1, line=4, severity="P1", impact="缺少空值检查", fix="增加空值测试")


def reply(rows):
    return {
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"content": json.dumps({"findings": rows})},
            }
        ]
    }


class Review(unittest.TestCase):
    def test_numbering(self):
        self.assertEqual(
            list(r.added(FILES[0]["patch"] + "\n@@ -7 +10 @@\n+x")), [4, 10]
        )

    def test_filter(self):
        files = [
            dict(filename=name, patch=FILES[0]["patch"])
            for name in [
                ".env.py",
                "data/example.py",
                "secrets.yaml",
                "a.key.py",
                "vendor/lib.js",
            ]
        ]
        files += [
            dict(
                filename="auth.py",
                patch=FILES[0]["patch"] + "\n+password = abcdefghijk",
            ),
            dict(filename="big.py", patch=FILES[0]["patch"] + "x" * 30000),
        ]
        self.assertEqual(
            r.prepare(files + FILES)[0],
            [dict(id=1, path="src/main.py", patch=FILES[0]["patch"])],
        )

    @patch.object(r, "request")
    def test_unconfigured(self, call):
        self.assertIn("AI 未运行", r.report(FILES, 1, "a", "", "")[0])
        call.assert_not_called()

    @patch.object(r, "request")
    def test_valid(self, call):
        call.return_value = reply([ROW])
        text, failed = r.report(FILES, 2, "a", "fake", "deepseek-flash")
        self.assertFalse(failed)
        self.assertIn("暂缓合并", text)
        self.assertIn("src/main.py L4", text)
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args.args[0], r.ENDPOINT)

    @patch.object(r, "request")
    def test_bad_output(self, call):
        for response in [
            reply([dict(ROW, line=3)]),
            reply([dict(ROW, severity="OK")]),
            reply([dict(ROW, file=0)]),
            {},
            reply("invalid"),
        ]:
            call.return_value = response
            self.assertTrue(r.report(FILES, 1, "a", "fake", "deepseek-flash")[1])

    @patch.object(r, "request", side_effect=TimeoutError("hidden token"))
    def test_provider_error(self, call):
        body, failed = r.report(FILES, 1, "a", "secret", "deepseek-flash")
        self.assertTrue(failed)
        self.assertNotIn("hidden token", body)

    def test_markup(self):
        self.assertNotIn("@", r.safe("@owner <script> https://example.org"))
        self.assertNotIn("<", r.safe("<script>"))

    @patch.object(r, "request")
    def test_event_guard_and_update(self, call):
        repo = "owner/test"
        pr = dict(
            state="open",
            draft=False,
            base=dict(ref="main"),
            user=dict(login="owner"),
            changed_files=1,
            head=dict(sha="abc", repo=dict(full_name=repo)),
        )
        with tempfile.TemporaryDirectory() as root:
            event = Path(root) / "event"
            with patch.dict(
                os.environ,
                GITHUB_EVENT_PATH=str(event),
                GITHUB_REPOSITORY=repo,
                GH_TOKEN="mock",
                GITHUB_STEP_SUMMARY=str(Path(root) / "summary"),
                REVIEW_KEY="",
                GITHUB_EVENT_NAME="workflow_run",
            ):
                for head in ("fork/test", repo):
                    pr["head"]["repo"]["full_name"] = head
                    event.write_text(
                        json.dumps(
                            dict(
                                workflow_run=dict(
                                    event="pull_request",
                                    conclusion="success",
                                    actor=pr["user"],
                                    head_repository=pr["head"]["repo"],
                                    path=".github/workflows/review-request.yml",
                                    head_sha="abc",
                                    pull_requests=[dict(number=1)],
                                )
                            )
                        )
                    )
                    if head != repo:
                        r.main()
                        call.assert_not_called()
                bot = dict(id=8, user=dict(login="github-actions[bot]"), body=r.MARK)
                call.side_effect = [pr, FILES, pr, [bot], pr, {}]
                r.main()
                self.assertEqual(call.call_args.args[-1], "PATCH")
                call.reset_mock()
                call.side_effect = [pr, FILES, dict(pr, head={"sha": "new"})]
                r.main()
                self.assertEqual(call.call_count, 3)
