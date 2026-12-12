"""Checks for the harness itself: hooks behave as intended and every config points at real files."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def hook(name: str, event: dict) -> dict | None:
    out = subprocess.run([sys.executable, REPO / "hooks" / name], input=json.dumps(event),
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out) if out.strip() else None


class JapaneseReply(unittest.TestCase):
    def test_english_reply_is_sent_back(self):
        result = hook("japanese-reply.py", {"last_assistant_message": "The settings now live in this repo. Nothing is committed yet."})
        self.assertEqual(result["decision"], "block")

    def test_japanese_reply_with_english_words_passes(self):
        self.assertIsNone(hook("japanese-reply.py", {"last_assistant_message": "DESIGN.md を Claude Code と Codex の両方に効くように直しました。"}))

    def test_code_and_short_replies_pass(self):
        self.assertIsNone(hook("japanese-reply.py", {"last_assistant_message": "OK"}))
        self.assertIsNone(hook("japanese-reply.py", {"last_assistant_message": "```python\nprint('a long line of English code here')\n```"}))

    def test_second_stop_is_not_sent_back(self):
        self.assertIsNone(hook("japanese-reply.py", {"stop_hook_active": True, "last_assistant_message": "The settings now live in this repo and are linked."}))


class Guard(unittest.TestCase):
    def deny(self, command):
        result = hook("guard.py", {"tool_input": {"command": command}})
        return bool(result) and result["hookSpecificOutput"]["permissionDecision"] == "deny"

    def test_secret_files_are_refused(self):
        for command in ("cat .env", "source ./.env.local", "cat ~/.ssh/id_ed25519", "cat ~/.config/zsh/local/keys.zsh",
                        "cat ~/.codex/auth.json", ["bash", "-lc", "cat ~/.aws/credentials"]):
            self.assertTrue(self.deny(command), command)

    def test_ordinary_commands_pass(self):
        for command in ("git status", "cat .env.example", "ls ~/.ssh", "grep env README.md", "python3 -m unittest"):
            self.assertFalse(self.deny(command), command)

    def test_non_shell_tools_pass(self):
        self.assertIsNone(hook("guard.py", {"tool_input": {"file_path": "README.md"}}))


class Configs(unittest.TestCase):
    def test_hook_scripts_exist(self):
        for path in ("claude/settings.json", "codex/hooks.json"):
            config = json.loads((REPO / path).read_text())
            for groups in config["hooks"].values():
                for group in groups:
                    for h in group["hooks"]:
                        if "MyHarness/hooks/" in h["command"]:
                            script = h["command"].split("MyHarness/")[1].split()[0]
                            self.assertTrue((REPO / script).is_file(), f"{path}: {script}")

    def test_every_skill_has_name_and_description(self):
        for skill in (REPO / "skills").iterdir():
            head = (skill / "SKILL.md").read_text().split("---")[1]
            self.assertIn(f"name: {skill.name}", head)
            self.assertIn("description: ", head)


if __name__ == "__main__":
    unittest.main()
