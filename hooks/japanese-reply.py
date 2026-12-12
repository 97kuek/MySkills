#!/usr/bin/env python3
"""Stop hook for Claude Code and Codex: send the turn back once if the final reply is in English."""
import json
import re
import sys

event = json.load(sys.stdin)
prose = re.sub(r"```.*?```|`[^`]*`|https?://\S+|\S+/\S+", " ", event.get("last_assistant_message") or "", flags=re.S)
latin = len(re.findall(r"[A-Za-z]", prose))
japanese = len(re.findall(r"[぀-ヿ一-鿿]", prose))
if not event.get("stop_hook_active") and latin >= 30 and japanese * 3 < latin:
    print(json.dumps({"decision": "block", "reason": "最後の返答が英語になっています。同じ内容を日本語で書き直してください。"},
                     ensure_ascii=False))
