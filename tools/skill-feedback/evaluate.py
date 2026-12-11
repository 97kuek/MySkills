"""Compare MySkills snapshots with Claude Code and Codex using synthetic cases."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import tomllib

_ENGINES = {"claude": Path(".claude/skills"), "codex": Path(".agents/skills")}
_SAFE_CLAUDE_SETTINGS = '{"disableAllHooks":true,"autoMemoryEnabled":false}'
_PREFLIGHT_TIMEOUT = 25
_CASE_TIMEOUT = 120
_SKILL_FILE = "SKILL.md"
_SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SHELL_OPERATORS = {"&&", "||", "|", ";", "&", ">", ">>", "<", "<<", "(", ")"}
_CATALOG_PROBE = json.dumps({
    "type": "control_request", "request_id": "catalog-probe",
    "request": {"subtype": "initialize", "hooks": {}, "agents": {}},
}) + "\n"


def _events(stdout: str) -> list[dict]:
    events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    if any(not isinstance(event, dict) for event in events):
        raise ValueError("invalid_event")
    return events


def _claude_catalog_ok(stdout: str, paths: dict[str, Path]) -> bool:
    for event in _events(stdout):
        response = event.get("response", {})
        if (event.get("type"), response.get("subtype"), response.get("request_id")) != (
            "control_response", "success", "catalog-probe",
        ):
            continue
        commands = response["response"]["commands"]
        for name in paths:
            matches = [command for command in commands if command.get("name") == name]
            if len(matches) != 1 or matches[0].get("descriptionEnding") != " (project)":
                return False
        return True
    return False


def _codex_catalog_ok(stdout: str, paths: dict[str, Path]) -> bool:
    blocks = (block.get("text", "") for item in json.loads(stdout)
              for block in item.get("content", []))
    sections = [section for block in blocks for section in re.findall(
        r"<skills_instructions>(.*?)</skills_instructions>", block, re.S,
    )]
    if len(sections) != 1:
        return False
    catalog = sections[0]
    roots = dict(re.findall(r"^- `(r\d+)` = `([^\n]+)`$", catalog, re.M))
    for name, path in paths.items():
        matches = re.findall(
            rf"^- {re.escape(name)}: [^\n]* \(file: ([^\n]+)\)$", catalog, re.M,
        )
        if len(matches) != 1:
            return False
        root, separator, relative = matches[0].partition("/")
        if not separator or root not in roots or (Path(roots[root]) / relative).resolve() != path:
            return False
    return True


def _file_skill(value: str, cwd: Path, paths: dict[str, Path]) -> tuple[str | None, bool]:
    path = Path(value)
    name = path.parent.name
    if path.name != _SKILL_FILE:
        return None, False
    resolved = (cwd / path).resolve()
    for skill, expected in paths.items():
        if resolved == expected:
            return skill, True
    return (name, False) if name in paths else (None, False)


def _claude_evidence(events: list[dict], cwd: Path, paths: dict[str, Path]) -> tuple[set[str], bool]:
    pending = {}
    observed = set()
    uncertain = False
    for event in events:
        for block in event.get("message", {}).get("content", []):
            if block.get("type") == "tool_use":
                tool = block.get("name")
                arguments = block.get("input", {})
                if tool == "Skill":
                    name = arguments.get("skill")
                    if name in paths:
                        pending[block["id"]] = (name, True)
                if tool == "Read":
                    name, from_project = _file_skill(arguments.get("file_path", ""), cwd, paths)
                    if name:
                        pending[block["id"]] = (name, from_project)
            if block.get("type") == "tool_result" and block.get("tool_use_id") in pending:
                name, from_project = pending.pop(block["tool_use_id"])
                if from_project and not block.get("is_error", False):
                    observed.add(name)
                else:
                    uncertain = True
    return observed, uncertain or bool(pending)


def _read_operands(command: str) -> tuple[list[str], bool]:
    tokens = shlex.split(command)
    if not tokens:
        return [], False
    if Path(tokens[0]).name in {"sh", "bash", "zsh"}:
        for index, arg in enumerate(tokens[1:-1], start=1):
            if arg.startswith("-") and "c" in arg[1:]:
                command = tokens[index + 1]
                break
    lexer = shlex.shlex(command, posix=True, punctuation_chars="|&;<>()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    tokens = list(lexer)
    if not tokens:
        return [], False
    executable = Path(tokens[0]).name
    compound = bool(_SHELL_OPERATORS.intersection(tokens))
    if executable in {"echo", "printf"} and not compound:
        return [], False
    if executable in {"cat", "sed", "head", "tail", "nl", "bat", "batcat"} and not compound:
        if not {"--help", "--version"}.intersection(tokens):
            return tokens[1:], True
    return tokens, False


def _codex_evidence(events: list[dict], cwd: Path, paths: dict[str, Path]) -> tuple[set[str], bool]:
    observed = set()
    uncertain = False
    for event in events:
        item = event.get("item", {})
        if (event.get("type"), item.get("type")) != ("item.completed", "command_execution"):
            continue
        command = item["command"]
        operands, direct_read = _read_operands(command)
        if direct_read:
            for operand in operands:
                name, from_project = _file_skill(operand, cwd, paths)
                if name:
                    if from_project and item.get("exit_code") == 0 and item.get("status") == "completed":
                        observed.add(name)
                    else:
                        uncertain = True
        elif operands and any(f"{name}/{_SKILL_FILE}" in command for name in paths):
            uncertain = True
    return observed, uncertain


def _untested(reason: str) -> dict:
    return {"status": "untested", "target_observed": None, "unexpected_skills": [], "reason": reason}


def _score(engine: str, stdout: str, returncode: int, cwd: Path, paths: dict[str, Path],
           target: str, case: dict) -> dict:
    if returncode:
        return _untested(f"cli_exit_{returncode}")
    try:
        events = _events(stdout)
        if engine == "claude":
            results = [event for event in events if event.get("type") == "result"]
            if len(results) != 1 or results[0].get("subtype") != "success" or results[0].get("is_error"):
                return _untested("incomplete_turn")
            answer = results[0]["result"]
            observed, uncertain = _claude_evidence(events, cwd, paths)
        else:
            if (not events or events[-1].get("type") != "turn.completed"
                    or any(event.get("type") == "turn.failed" for event in events)):
                return _untested("incomplete_turn")
            messages = [event["item"]["text"] for event in events
                        if event.get("type") == "item.completed"
                        and event.get("item", {}).get("type") == "agent_message"]
            answer = messages[-1] if messages else ""
            observed, uncertain = _codex_evidence(events, cwd, paths)
        if not isinstance(answer, str) or not answer.strip():
            return _untested("missing_answer")
    except (KeyError, TypeError, AttributeError, ValueError, OSError, RuntimeError):
        return _untested("unreadable_stream")

    unexpected = sorted(observed - {target})
    if uncertain:
        return {**_untested("unverified_skill_read"),
                "target_observed": True if target in observed else None,
                "unexpected_skills": unexpected}

    target_observed = target in observed
    missing = [index for index, text in enumerate(case.get("contains", [])) if text not in answer]
    forbidden = [index for index, text in enumerate(case.get("omits", [])) if text in answer]
    passed = target_observed == case["expect_skill"] and not (unexpected or missing or forbidden)
    return {"status": "pass" if passed else "fail", "target_observed": target_observed,
            "unexpected_skills": unexpected, "missing_contains": missing, "matched_omits": forbidden}


def _run(cmd: list[str], cwd: Path, env: dict[str, str], stdin: str,
         timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, env=env, input=stdin, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, check=False)


def _table_for_codex(skill_dirs: dict[str, Path], env: dict[str, str]) -> str:
    home = Path.home()
    codex_home = Path(env.get("CODEX_HOME") or home / ".codex").expanduser()
    preload = codex_home / "config.toml"
    entries = {}
    if preload.is_file():
        with preload.open("rb") as config:
            for record in tomllib.load(config).get("skills", {}).get("config", []):
                setting_path = record["path"]
                enabled = record.get("enabled", True)
                if isinstance(setting_path, str) and isinstance(enabled, bool):
                    entries[setting_path] = enabled

    for name, directory in skill_dirs.items():
        paths = {directory / _SKILL_FILE}
        for root in (home / ".agents/skills", codex_home / "skills"):
            paths.add(root / name / _SKILL_FILE)
            paths.update(root.glob(f"**/{name}/{_SKILL_FILE}"))
        for path in paths:
            if path.is_file():
                entries[str(path)] = False
                entries[str(path.resolve())] = False

    records = (f"{{path={json.dumps(path, ensure_ascii=False)},enabled={str(enabled).lower()}}}"
               for path, enabled in sorted(entries.items()))
    return "skills.config=[" + ",".join(records) + "]"


def _commands(engine: str, skill_dirs: dict[str, Path],
              env: dict[str, str]) -> tuple[list[str], list[str], str]:
    binary = shutil.which(engine, path=env.get("PATH"))
    if not binary:
        raise FileNotFoundError
    if engine == "claude":
        base = [binary, "--print", "--verbose", "--output-format", "stream-json",
                "--no-session-persistence", "--setting-sources", "project",
                "--settings", _SAFE_CLAUDE_SETTINGS, "--strict-mcp-config",
                "--mcp-config", '{"mcpServers":{}}', "--tools=Read,Skill",
                "--permission-mode", "dontAsk", "--permission-prompts", "none",
                "--no-chrome", "--prompt-suggestions", "false"]
        return base + ["--input-format", "stream-json"], base, _CATALOG_PROBE
    settings = ["--disable", "hooks", "--disable", "plugins", "--disable", "remote_plugin",
                "--disable", "apps", "-c", "mcp_servers={}", "-c", 'web_search="disabled"',
                "-c", 'approval_policy="never"', "-c", 'sandbox_mode="read-only"',
                "-c", "analytics.enabled=false", "-c", _table_for_codex(skill_dirs, env)]
    return ([binary, "debug", "prompt-input", *settings],
            [binary, "exec", "--ephemeral", "--sandbox", "read-only",
             "--skip-git-repo-check", "--json", *settings, "-"], "")


def _skill_paths(repo: Path) -> dict[str, Path]:
    return {directory.name: directory for directory in sorted(repo.iterdir())
            if _SKILL_NAME.fullmatch(directory.name) and directory.is_dir()
            and not directory.is_symlink() and (directory / _SKILL_FILE).is_file()}


def _tracked_files(repo: Path, skill_dirs: dict[str, Path]) -> dict[Path, bytes]:
    git = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others",
                          "--exclude-standard", "--", *skill_dirs],
                         capture_output=True, check=True, timeout=_PREFLIGHT_TIMEOUT)
    snapshot = {}
    for value in git.stdout.split(b"\0"):
        if not value:
            continue
        relative = Path(os.fsdecode(value))
        if len(relative.parts) < 2 or (
            relative.parts[1] != _SKILL_FILE and relative.parts[1] not in {"references", "scripts", "assets", "agents"}
        ):
            continue
        source = repo / relative
        if source.is_file() and source.resolve() == source and not source.is_symlink():
            snapshot[relative] = source.read_bytes()
    return snapshot


def _validate(repo: Path, relative: str, proposed_text: str, cases: list[dict]) -> tuple[Path, dict]:
    path = Path(relative)
    if (path.is_absolute() or len(path.parts) < 2 or ".." in path.parts
            or not isinstance(proposed_text, str) or not proposed_text.strip()):
        raise ValueError("invalid_proposal_path_or_text")
    skill_dirs = _skill_paths(repo)
    if path.parts[0] not in skill_dirs or not cases:
        raise ValueError("skill_or_cases_missing")
    for case in cases:
        if (not isinstance(case.get("prompt"), str) or not case["prompt"].strip()
                or type(case.get("expect_skill")) is not bool):
            raise ValueError("invalid_test_case")
        for field in ("contains", "omits"):
            values = case.get(field, [])
            if not isinstance(values, list) or not all(isinstance(value, str) and value for value in values):
                raise ValueError("invalid_literal_checks")
    return path, skill_dirs


def _prepare(snapshot: dict[Path, bytes], root: Path, relative: Path,
             proposed_text: str | None) -> None:
    for path, content in snapshot.items():
        destination = root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
    if proposed_text is not None:
        (root / relative).write_text(proposed_text, encoding="utf-8")


def compare(repo: Path, relative: str, proposed_text: str, cases: list[dict]) -> dict:
    """Return a compact baseline/candidate matrix. Case and check indices start at zero."""
    repo = repo.resolve()
    runs = []
    try:
        path, skill_dirs = _validate(repo, relative, proposed_text, cases)
        snapshot = _tracked_files(repo, skill_dirs)
        if path not in snapshot or any(Path(name) / _SKILL_FILE not in snapshot for name in skill_dirs):
            return {"passed": False, "runs": runs, "error": "unavailable_tracked_skill_files"}
    except (ValueError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
        return {"passed": False, "runs": runs, "error": "invalid_or_unavailable_inputs"}

    target = path.parts[0]
    env = dict(os.environ)
    env.update(CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
    try:
        with tempfile.TemporaryDirectory(prefix="myskills-eval-") as directory:
            isolated = Path(directory).resolve()
            for engine, catalog_dir in _ENGINES.items():
                for version, proposal in (("baseline", None), ("candidate", proposed_text)):
                    cwd = isolated / engine / version
                    root = cwd / catalog_dir
                    _prepare(snapshot, root, path, proposal)
                    paths = {name: root / name / _SKILL_FILE for name in skill_dirs}
                    failed = None
                    try:
                        preflight, command, probe = _commands(engine, skill_dirs, env)
                        result = _run(preflight, cwd, env, probe, _PREFLIGHT_TIMEOUT)
                        if result.returncode:
                            failed = f"catalog_cli_exit_{result.returncode}"
                        else:
                            catalog_ok = _claude_catalog_ok if engine == "claude" else _codex_catalog_ok
                            if not catalog_ok(result.stdout, paths):
                                failed = "catalog_isolation_unverified"
                    except subprocess.TimeoutExpired:
                        failed = "catalog_timeout"
                    except FileNotFoundError:
                        failed = "cli_unavailable"
                    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError):
                        failed = "catalog_unavailable"

                    for index, case in enumerate(cases):
                        if failed:
                            score = _untested(failed)
                        else:
                            try:
                                result = _run(command, cwd, env, case["prompt"], _CASE_TIMEOUT)
                                score = _score(engine, result.stdout, result.returncode, cwd, paths,
                                               target, case)
                            except subprocess.TimeoutExpired:
                                score = _untested("case_timeout")
                            except OSError:
                                score = _untested("cli_unavailable")
                        runs.append({"engine": engine, "version": version, "case": index,
                                     "expected_skill": case["expect_skill"], **score})
    except (OSError, ValueError):
        return {"passed": False, "target": target, "runs": runs, "error": "snapshot_unavailable"}

    result = {"passed": False, "target": target, "runs": runs}
    if any(run["status"] == "untested" for run in runs):
        return {**result, "error": "comparison_incomplete"}
    result["passed"] = all(run["status"] == "pass" for run in runs if run["version"] == "candidate")
    return result
