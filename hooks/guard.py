#!/usr/bin/env python3
"""PreToolUse hook for Claude Code and Codex: refuse shell commands that touch secret files."""
import json
import re
import sys

SECRETS = re.compile(r"""\.ssh/id_|\.config/zsh/local/|\.codex/auth\.json|\.aws/credentials|gh/hosts\.yml|\.npmrc"""
                     r"""|\.docker/config\.json|gcloud/(credentials\.db|application_default_credentials\.json)"""
                     r"""|(^|[\s/'"=<])\.env(\.local|\.development|\.production|\.staging|\.test|\.[\w-]+\.local)?($|[\s'";|&>)])""")

command = json.load(sys.stdin).get("tool_input", {}).get("command") or ""
if isinstance(command, list):
    command = " ".join(command)
if SECRETS.search(command):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "秘密情報のファイルは読まない。必要なら、利用者に値を設定してもらう。"}},
        ensure_ascii=False))
