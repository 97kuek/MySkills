import json
import tempfile
import unittest
from pathlib import Path

from evaluate import _claude_catalog_ok, _codex_catalog_ok, _score


def jsonl(*events):
    return "\n".join(json.dumps(event) for event in events)


def claude_use(name, call_id):
    return {
        "type": "assistant",
        "message": {"content": [{
            "type": "tool_use", "name": "Skill", "id": call_id,
            "input": {"skill": name},
        }]},
    }


def claude_result(call_id, error=False):
    return {
        "type": "user",
        "message": {"content": [{
            "type": "tool_result", "tool_use_id": call_id, "is_error": error,
        }]},
    }


def codex_command(command, exit_code=0):
    return {"type": "item.completed", "item": {
        "type": "command_execution", "command": command, "exit_code": exit_code,
        "status": "completed" if exit_code == 0 else "failed",
    }}


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "project"
        self.skills = {
            name: self.project / name / "SKILL.md" for name in ("demo", "other")
        }
        for path in self.skills.values():
            path.parent.mkdir(parents=True)
            path.touch()

    def score(self, engine, text, expected, **criteria):
        return _score(engine, text, criteria.pop("returncode", 0), self.project,
                      self.skills, "demo", {"expect_skill": expected, **criteria})

    def test_claude_positive_uses_successful_skill_event_and_literal_checks(self):
        stdout = jsonl(
            claude_use("demo", "use-1"), claude_result("use-1"),
            {"type": "result", "subtype": "success", "is_error": False,
             "result": "要点。秘密の応答"},
        )
        result = self.score("claude", stdout, True, contains=["要点"], omits=["末尾"])
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["target_observed"])
        self.assertEqual(result["unexpected_skills"], [])
        self.assertNotIn("秘密の応答", json.dumps(result, ensure_ascii=False))

    def test_claude_near_negative_ignores_skill_named_in_answer(self):
        stdout = jsonl({"type": "result", "subtype": "success", "is_error": False,
                        "result": "Example file demo/SKILL.md"})
        result = self.score("claude", stdout, False)
        self.assertEqual(result["status"], "pass")
        self.assertFalse(result["target_observed"])

    def test_claude_failed_skill_attempt_is_untested(self):
        stdout = jsonl(claude_use("demo", "bad"), claude_result("bad", True),
                       {"type": "result", "subtype": "success", "is_error": False,
                        "result": "Translation"})
        result = self.score("claude", stdout, False)
        self.assertEqual(result["status"], "untested")
        self.assertIsNone(result["target_observed"])

    def test_unexpected_skill_and_output_mismatch_fail(self):
        stdout = jsonl(claude_use("demo", "one"), claude_result("one"),
                       claude_use("other", "two"), claude_result("two"),
                       {"type": "result", "subtype": "success", "is_error": False,
                        "result": "No heading"})
        result = self.score("claude", stdout, True, contains=["Summary"], omits=["heading"])
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["unexpected_skills"], ["other"])
        self.assertEqual(result["missing_contains"], [0])
        self.assertEqual(result["matched_omits"], [0])

    def test_cli_failure_or_truncated_stream_is_untested(self):
        complete = jsonl({"type": "result", "subtype": "success", "is_error": False,
                          "result": "test"})
        with self.subTest("nonzero exit"):
            self.assertEqual(self.score("claude", complete, False, returncode=1)["status"],
                             "untested")
        with self.subTest("truncated"):
            self.assertEqual(self.score("claude", '{"type":', False)["status"], "untested")
        with self.subTest("codex turn failed"):
            failed = jsonl({"type": "turn.failed", "error": {"message": "private error"}})
            result = self.score("codex", failed, False)
            self.assertEqual(result["status"], "untested")
            self.assertNotIn("private error", json.dumps(result))

    def test_codex_read_from_project_skill_is_observed(self):
        stdout = jsonl(
            codex_command("/bin/zsh -lc 'sed -n \"1,80p\" demo/SKILL.md'"),
            {"type": "item.completed", "item": {"type": "agent_message", "text": "要点"}},
            {"type": "turn.completed"},
        )
        result = self.score("codex", stdout, True, contains=["要点"])
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["target_observed"])

    def test_codex_printed_skill_path_is_not_an_observed_read(self):
        stdout = jsonl(
            codex_command("echo demo/SKILL.md"),
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Translation"}},
            {"type": "turn.completed"},
        )
        result = self.score("codex", stdout, False)
        self.assertEqual(result["status"], "pass")
        self.assertFalse(result["target_observed"])

    def test_codex_compound_command_cannot_hide_unverified_read(self):
        for command in ("echo hello; cat demo/SKILL.md", "cat ordinary.md | cat demo/SKILL.md"):
            stdout = jsonl(
                codex_command(command),
                {"type": "item.completed", "item": {"type": "agent_message", "text": "Translation"}},
                {"type": "turn.completed"},
            )
            with self.subTest(command=command):
                self.assertEqual(self.score("codex", stdout, False)["status"], "untested")

    def test_codex_read_from_live_same_name_is_untested(self):
        live = self.root / "live/demo/SKILL.md"
        stdout = jsonl(
            codex_command(f"cat {live}"),
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Translation"}},
            {"type": "turn.completed"},
        )
        result = self.score("codex", stdout, True)
        self.assertEqual(result["status"], "untested")
        self.assertIsNone(result["target_observed"])

    def test_codex_unsupported_read_is_untested(self):
        stdout = jsonl(
            codex_command("python3 -c \"print(open('demo/SKILL.md').read())\""),
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Translation"}},
            {"type": "turn.completed"},
        )
        self.assertEqual(self.score("codex", stdout, False)["status"], "untested")

    def test_claude_catalog_requires_project_source_and_no_duplicates(self):
        project_commands = [{"name": name, "descriptionEnding": " (project)"}
                            for name in self.skills]
        for addition, expected in [
            ([], True), ([{"name": "demo", "descriptionEnding": " (user)"}], False),
        ]:
            output = jsonl({"type": "control_response", "response": {
                "subtype": "success", "request_id": "catalog-probe",
                "response": {"commands": project_commands + addition},
            }})
            with self.subTest(addition=addition):
                self.assertEqual(_claude_catalog_ok(output, self.skills), expected)

    def test_codex_catalog_requires_exact_project_paths_and_no_duplicates(self):
        description = (
            f"<skills_instructions>\n- `r0` = `{self.project}`\n"
            f"- `r1` = `{self.root / 'live'}`\n"
            "- demo: Project edition (file: r0/demo/SKILL.md)\n"
            "- other: Project edition (file: r0/other/SKILL.md)\n"
        )
        for addition, expected in [
            ("", True), ("- demo: User edition (file: r1/demo/SKILL.md)\n", False),
        ]:
            output = json.dumps([{"type": "message", "role": "developer", "content": [{
                "type": "input_text", "text": description + addition + "</skills_instructions>",
            }]}])
            with self.subTest(addition=addition):
                self.assertEqual(_codex_catalog_ok(output, self.skills), expected)


if __name__ == "__main__":
    unittest.main()
