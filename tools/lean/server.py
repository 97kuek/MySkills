"""MCP server with one tool: check a Lean 4 file (with Mathlib) in a network-disabled container."""
import re
import subprocess
import sys
import uuid

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

IMAGE = "myharness-lean:4.36.0"
MAX_OUTPUT = 6000
STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
# Appended to every file: report the axioms behind each declaration the file adds.
# `sorry` shows up as sorryAx, `native_decide` as an auxiliary `..._native...` axiom, a new `axiom` by its name.
AXIOM_REPORT = """
open Lean in
run_cmd do
  for (name, _) in (← getEnv).constants.map₂.toList do
    unless name.isInternal do
      logInfo m!"AXIOMS {name}: {(← collectAxioms name).toList}"
"""
AXIOM_LINE = re.compile(r"^(?:.*info: )?AXIOMS (\S+): \[(.*)\]$", re.M)

mcp = MCPServer("lean")


def run_lean(code: str, timeout: int = 300) -> dict:
    name = "myharness-lean-" + uuid.uuid4().hex[:12]
    command = ["docker", "run", "--rm", "-i", "--name", name, "--pull=never", "--network=none",
               "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
               "--user=65534:65534", "--pids-limit=64", "--memory=6g", "--cpus=4",
               "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=64m", "-e", "HOME=/tmp", IMAGE]
    try:
        result = subprocess.run(command, input="import Lean\n" + code + "\n" + AXIOM_REPORT,
                                capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        return {"ok": False, "messages": f"Timed out after {timeout} seconds."}
    output = (result.stdout + result.stderr).strip()
    extra = sorted({a.strip() for _, axioms in AXIOM_LINE.findall(output) for a in axioms.split(",")
                    if a.strip() and a.strip() not in STANDARD_AXIOMS})
    messages = AXIOM_LINE.sub("", output).strip()
    if len(messages) > MAX_OUTPUT:
        messages = messages[:MAX_OUTPUT] + "\n... (output cut)"
    return {"ok": result.returncode == 0 and not extra, "nonstandard_axioms": extra, "messages": messages}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False))
def lean_check(code: str, timeout: int = 300) -> dict:
    """Compile a complete Lean 4 file and return its messages.

    The file may import Mathlib (`import Mathlib`, or only the modules it needs, which is faster)
    and use any Lean command: definitions, theorems, `example`, `#eval`, `#check`, `decide`,
    `exact?`. `ok` is true only when there are no errors and every declaration depends on the
    standard axioms alone; `sorry` (sorryAx), `native_decide` and new `axiom`s are listed in
    `nonstandard_axioms`. Output of `#eval` and `#check` appears in `messages`. No network access.
    """
    return run_lean(code, timeout)


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        good = run_lean("import Mathlib.Tactic\ntheorem t : (2 : ℕ) + 2 = 4 := by norm_num\n#eval 6 * 7\n")
        bad = run_lean("theorem u : 1 = 2 := by sorry\n")
        passed = good["ok"] and "42" in good["messages"] and not bad["ok"] and "sorryAx" in bad["nonstandard_axioms"]
        print("OK" if passed else f"FAILED\n{good}\n{bad}")
        sys.exit(0 if passed else 1)
    mcp.run()
