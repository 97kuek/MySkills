import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import workflow


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.entry = self.repo / "technical-explainer" / "SKILL.md"
        self.entry.parent.mkdir(parents=True)
        self.original = "---\nname: technical-explainer\ndescription: 技術の説明\n---\n\n# 説明\n"
        self.entry.write_text(self.original, encoding="utf-8")
        self.store = workflow.Store(self.root / "state", self.repo)
        self.addCleanup(self.temporary.cleanup)

    def submit(self, text, source="claude", profile="", event_id=""):
        return self.store.capture(source, {
            "hook_event_name": "UserPromptSubmit", "prompt": text, "cwd": str(self.repo),
            "session_id": "sample", "turn_id": event_id, "transcript_path": "/SHOULD-NOT-BE-STORED",
        }, profile)

    def draft(self, kind, feedback_ids=(), text=None):
        return self.store.propose(kind, {
            "title": "説明の主張を明確にする",
            "path": "technical-explainer/SKILL.md",
            "text": text or self.original + "成果を一文で先に書く。\n",
            "feedback_ids": list(feedback_ids),
            "cases": [{"prompt": "顧客への実装報告を作って。", "expect_skill": True},
                      {"prompt": "誤字だけ直して。", "expect_skill": False}],
        })

    def test_capture_explicit_only_and_deduplicates_an_event(self):
        self.assertIsNone(self.submit("今回は短くしてください。"))
        self.assertIsNone(self.submit("「次から短く」と言うテストを作ってください。"))
        self.assertIsNone(self.submit("次から短くするにはどうすればいいですか？"))
        self.assertIsNone(self.submit("次からは api_key=abcdef1234567890 を使ってください。"))
        candidate = self.submit("直してありがとう。次からは、成果を先に書いてください。\n今回の契約番号は123。", event_id="x")
        self.assertIsNotNone(candidate)
        self.submit("次からは、成果を先に書いてください。", event_id="x")
        self.submit("次からは、成果を先に書いてください。", event_id="y")
        record = self.store.inbox()["feedback"][0]
        self.assertEqual(record["text"], "成果を先に書いてください。")
        self.assertEqual(record["occurrences"], 2)
        self.assertNotIn("123", json.dumps(record, ensure_ascii=False))
        self.assertNotIn("SHOULD-NOT-BE-STORED", json.dumps(record, ensure_ascii=False))

    def test_work_feedback_requires_explicit_generalization(self):
        with patch.dict("os.environ", {"MYSKILLS_FEEDBACK_WORK_PROFILE": ".claude-work"}):
            work = self.submit("次からは、仕事用の検証結果を先に書いてください。", profile="/home/.claude-work")
        self.assertEqual(self.store.inbox()["work_pending"], 1)
        self.assertFalse(self.store.inbox()["feedback"])
        with self.assertRaises(ValueError):
            self.draft("weekly", [work])
        self.store.promote(work, "検証結果を先に示す。")
        self.assertEqual(self.store.inbox()["work_pending"], 0)
        self.assertEqual(self.store.inbox()["feedback"][0]["text"], "検証結果を先に示す。")

    def test_work_report_and_approval_guard(self):
        feedback = self.submit("次からは、成果を先に書いてください。")
        proposal_id = self.draft("weekly", [feedback])
        self.assertEqual(self.entry.read_text(), self.original)
        self.assertIn("+成果を一文で先に書く。", self.store.inspect(proposal_id)["diff"])
        with self.assertRaises(ValueError):
            self.store.apply(proposal_id, "wrong")
        with self.assertRaises(ValueError):
            self.store.apply(proposal_id, proposal_id)
        self.assertEqual(self.entry.read_text(), self.original)
        with patch.object(workflow, "compare", return_value={"passed": True, "runs": []}):
            self.store.test(proposal_id)
        with self.assertRaises(ValueError):
            self.store.apply(proposal_id, proposal_id)
        self.assertIsNone(self.submit(f"「MySkills 提案 {proposal_id} を承認」と入力してください。"))
        with self.assertRaises(ValueError):
            self.store.apply(proposal_id, proposal_id)
        self.assertEqual(self.submit(f"MySkills 提案 {proposal_id} を承認"), proposal_id)
        self.store.apply(proposal_id, proposal_id)
        self.assertIn("成果を一文で先に書く。", self.entry.read_text())
        self.assertFalse(self.store.inbox()["feedback"])
        self.assertEqual(len(self.store.regressions("technical-explainer")), 2)

    def test_stale_proposal_cannot_be_applied(self):
        proposal = self.draft("monthly", text=self.original.replace("# 説明", "# 解説"))
        with patch.object(workflow, "compare", return_value={"passed": True, "runs": []}):
            self.store.test(proposal)
        self.submit(f"MySkills 提案 {proposal} を承認")
        self.entry.write_text(self.original + "編集中。\n")
        with self.assertRaises(ValueError):
            self.store.apply(proposal, proposal)
        self.assertTrue(self.entry.read_text().endswith("編集中。\n"))

    def test_monthly_cannot_increase_instruction_length(self):
        with self.assertRaises(ValueError):
            self.draft("monthly")

    def test_neither_reject_nor_failed_case_writes_the_repo(self):
        proposal = self.draft("monthly", text=self.original.replace("# 説明", "# 解説"))
        with patch.object(workflow, "compare", return_value={"passed": False, "runs": []}):
            self.store.test(proposal)
        with self.assertRaises(ValueError):
            self.store.apply(proposal, proposal)
        self.store.reject(proposal, proposal)
        self.assertEqual(self.entry.read_text(), self.original)
        self.assertEqual(self.store.inspect(proposal)["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
