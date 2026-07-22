#!/usr/bin/env python3
"""Offline package doctor for the generate-road-trip-guide skill.

Validate the installed skill structure and run deterministic local smoke tests.
This script intentionally does not use the network or claim that a live Browser,
booking site, map provider, spreadsheet renderer, or document renderer works.
"""

from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import types


EXPECTED_NAME = "generate-road-trip-guide"
REQUIRED_PATHS = (
    "SKILL.md",
    "agents/openai.yaml",
    "assets/guide-template.md",
    "assets/pdf-theme.css",
    "references/accommodation-and-bookings.md",
    "references/budget-model.md",
    "references/china-domestic.md",
    "references/environment-preflight.md",
    "references/food-and-dining.md",
    "references/output-contract.md",
    "references/pdf-design-system.md",
    "references/research-and-safety.md",
    "references/transportation-and-connections.md",
    "references/trip-workspace.md",
    "scripts/audit_budget.py",
    "scripts/check_environment.py",
    "scripts/doctor.py",
    "scripts/init_trip_workspace.py",
    "scripts/render_guide_pdf.cjs",
    "scripts/validate_guide.py",
)
PYTHON_CLIS = (
    "scripts/audit_budget.py",
    "scripts/check_environment.py",
    "scripts/init_trip_workspace.py",
    "scripts/validate_guide.py",
)
RESOURCE_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])((?:references|scripts|assets|agents)/[A-Za-z0-9._/-]+)"
)
MAX_SKILL_LINES = 500
MAX_SKILL_WORDS = 5000
EARLY_WARNING_LINES = 220
EARLY_WARNING_BYTES = 24_000
TEXT_EXTENSIONS = {".md", ".py", ".cjs", ".css", ".yaml", ".yml", ".json"}
FORBIDDEN_AUXILIARY_DOCS = {
    "README.md",
    "CHANGELOG.md",
    "INSTALLATION_GUIDE.md",
    "QUICK_REFERENCE.md",
}


def add_check(
    checks: list[dict],
    check_id: str,
    status: str,
    detail: str,
    remediation: str = "",
) -> None:
    checks.append(
        {
            "id": check_id,
            "status": status,
            "detail": detail,
            "remediation": remediation,
        }
    )


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def unquote_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid quoted scalar: {exc}") from exc
        if not isinstance(parsed, str):
            raise ValueError("quoted scalar is not a string")
        return parsed
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, flags=re.S)
    if not match:
        raise ValueError("SKILL.md does not start with valid YAML frontmatter")
    fields: dict[str, str] = {}
    for line_number, raw in enumerate(match.group(1).splitlines(), start=2):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[:1].isspace() or ":" not in raw:
            raise ValueError(f"unsupported frontmatter syntax on line {line_number}")
        key, value = raw.split(":", 1)
        key = key.strip()
        if not re.fullmatch(r"[a-z][a-z0-9-]*", key):
            raise ValueError(f"invalid frontmatter key {key!r}")
        if key in fields:
            raise ValueError(f"duplicate frontmatter key {key!r}")
        fields[key] = unquote_scalar(value)
    return fields, text[match.end() :]


def extract_resource_tokens(text: str) -> set[str]:
    tokens: set[str] = set()
    for value in re.findall(r"`([^`\r\n]+)`", text):
        candidate = value.strip().replace("\\", "/").split("#", 1)[0]
        tokens.update(RESOURCE_PATH_RE.findall(candidate))
    for value in re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text):
        candidate = value.strip().strip("<>").replace("\\", "/").split("#", 1)[0]
        tokens.update(RESOURCE_PATH_RE.findall(candidate))
    return tokens


def check_frontmatter_and_size(root: Path, checks: list[dict]) -> None:
    skill_path = root / "SKILL.md"
    try:
        text = read_utf8(skill_path)
        fields, body = parse_frontmatter(text)
    except (OSError, UnicodeError, ValueError) as exc:
        add_check(checks, "frontmatter", "fail", str(exc), "Repair SKILL.md frontmatter.")
        return

    unexpected = sorted(set(fields) - {"name", "description"})
    problems: list[str] = []
    if fields.get("name") != EXPECTED_NAME:
        problems.append(f"name is {fields.get('name')!r}, expected {EXPECTED_NAME!r}")
    description = fields.get("description", "").strip()
    if not description:
        problems.append("description is missing")
    elif len(description) > 1024:
        problems.append(f"description is {len(description)} characters; maximum is 1024")
    elif "<" in description or ">" in description:
        problems.append("description contains angle brackets")
    if unexpected:
        problems.append("unexpected keys: " + ", ".join(unexpected))
    add_check(
        checks,
        "frontmatter",
        "fail" if problems else "pass",
        "; ".join(problems) if problems else f"name and {len(description)}-character description are valid",
        "Keep only name and description, and keep the folder/name/trigger description aligned.",
    )

    body_lines = len(body.splitlines())
    body_words = len(re.findall(r"\S+", body))
    body_bytes = len(body.encode("utf-8"))
    if body_lines > MAX_SKILL_LINES or body_words > MAX_SKILL_WORDS:
        status = "fail"
        remediation = "Move stage-specific detail into directly linked references."
    elif body_lines > EARLY_WARNING_LINES or body_bytes > EARLY_WARNING_BYTES:
        status = "warn"
        remediation = "Review for duplicated stage detail before the official limits are reached."
    else:
        status = "pass"
        remediation = ""
    add_check(
        checks,
        "progressive-disclosure-size",
        status,
        f"body={body_lines} lines, {body_words} whitespace tokens, {body_bytes} UTF-8 bytes",
        remediation,
    )


def check_resource_graph(root: Path, checks: list[dict]) -> None:
    missing = [relative for relative in REQUIRED_PATHS if not (root / relative).is_file()]
    add_check(
        checks,
        "required-resources",
        "fail" if missing else "pass",
        "missing: " + ", ".join(missing) if missing else f"all {len(REQUIRED_PATHS)} required files exist",
        "Restore missing package resources or update the package contract deliberately.",
    )
    if not (root / "SKILL.md").is_file():
        return

    try:
        skill_text = read_utf8(root / "SKILL.md")
    except (OSError, UnicodeError) as exc:
        add_check(checks, "direct-resource-routing", "fail", str(exc))
        return
    direct = extract_resource_tokens(skill_text)
    broken = sorted(token for token in direct if not (root / token).is_file())
    references = {
        path.relative_to(root).as_posix()
        for path in (root / "references").glob("*.md")
        if path.is_file()
    }
    unlinked_references = sorted(references - direct)
    routed_scripts_assets: set[str] = set()
    for folder in ("scripts", "assets"):
        directory = root / folder
        if not directory.is_dir():
            continue
        routed_scripts_assets.update(
            path.relative_to(root).as_posix()
            for path in directory.iterdir()
            if path.is_file() and path.suffix.lower() in {".py", ".cjs", ".md", ".css"}
        )
    unlinked_resources = sorted(routed_scripts_assets - direct)
    graph_problems = []
    if broken:
        graph_problems.append("broken direct links: " + ", ".join(broken))
    if unlinked_references:
        graph_problems.append("references not linked from SKILL.md: " + ", ".join(unlinked_references))
    if unlinked_resources:
        graph_problems.append("scripts/assets not routed from SKILL.md: " + ", ".join(unlinked_resources))
    add_check(
        checks,
        "direct-resource-routing",
        "fail" if graph_problems else "pass",
        "; ".join(graph_problems) if graph_problems else f"{len(direct)} resources are directly routed from SKILL.md",
        "Link every bundled reference and operational script/asset directly from SKILL.md.",
    )

    internal_broken: list[str] = []
    markdown_files = [root / "SKILL.md", *sorted((root / "references").glob("*.md"))]
    for source in markdown_files:
        try:
            text = read_utf8(source)
        except (OSError, UnicodeError) as exc:
            internal_broken.append(f"{source.name}: unreadable ({exc})")
            continue
        code_tokens = re.findall(r"`([^`\r\n]+)`", text)
        link_tokens = re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text)
        for raw in [*code_tokens, *link_tokens]:
            token = raw.strip().strip("<>").replace("\\", "/").split("#", 1)[0]
            rooted = RESOURCE_PATH_RE.findall(token)
            if rooted:
                for resource in rooted:
                    if not (root / resource).is_file():
                        internal_broken.append(
                            f"{source.relative_to(root).as_posix()} -> {resource}"
                        )
            elif source.parent.name == "references" and re.fullmatch(
                r"[A-Za-z0-9_.-]+\.md", token
            ):
                if not (source.parent / token).is_file():
                    internal_broken.append(
                        f"{source.relative_to(root).as_posix()} -> {token}"
                    )
    add_check(
        checks,
        "internal-resource-links",
        "fail" if internal_broken else "pass",
        "broken: " + "; ".join(sorted(set(internal_broken))[:20]) if internal_broken else "all recognized local resource links resolve",
        "Fix the path or restore the referenced file.",
    )

    missing_toc: list[str] = []
    for reference in sorted((root / "references").glob("*.md")):
        try:
            text = read_utf8(reference)
        except (OSError, UnicodeError):
            continue
        lines = text.splitlines()
        if len(lines) > 100 and not re.search(r"^## Contents\s*$", text, flags=re.M):
            missing_toc.append(f"{reference.name} ({len(lines)} lines)")
    add_check(
        checks,
        "long-reference-toc",
        "warn" if missing_toc else "pass",
        "missing Contents: " + ", ".join(missing_toc) if missing_toc else "every reference over 100 lines has a Contents section",
        "Add a short Contents list near the top of each long reference.",
    )


def check_encoding_and_hygiene(root: Path, checks: list[dict]) -> None:
    invalid_utf8: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        try:
            read_utf8(path)
        except (OSError, UnicodeError) as exc:
            invalid_utf8.append(f"{path.relative_to(root).as_posix()}: {exc}")
    add_check(
        checks,
        "utf8-package-text",
        "fail" if invalid_utf8 else "pass",
        "; ".join(invalid_utf8[:20]) if invalid_utf8 else "all package text resources decode as UTF-8",
        "Rewrite the affected generated or edited text file as UTF-8.",
    )

    forbidden = sorted(name for name in FORBIDDEN_AUXILIARY_DOCS if (root / name).exists())
    generated = sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.name == "__pycache__" or (path.is_file() and path.suffix.lower() == ".pyc")
    )
    problems = []
    if forbidden:
        problems.append("auxiliary docs: " + ", ".join(forbidden))
    if generated:
        problems.append("generated cache files: " + ", ".join(generated[:20]))
    add_check(
        checks,
        "package-hygiene",
        "warn" if problems else "pass",
        "; ".join(problems) if problems else "no auxiliary documentation or generated bytecode cache is bundled",
        "Remove generated caches and fold essential instructions into SKILL.md or a routed reference.",
    )


def parse_openai_interface(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "interface:":
        raise ValueError("top-level interface mapping is missing")
    values: dict[str, str] = {}
    for line_number, raw in enumerate(lines[1:], start=2):
        if not raw.strip():
            continue
        match = re.fullmatch(r"  ([a-z][a-z0-9_]*):\s*(.+)", raw)
        if not match:
            raise ValueError(f"unsupported agents/openai.yaml syntax on line {line_number}")
        key, scalar = match.groups()
        if key in values:
            raise ValueError(f"duplicate interface field {key!r}")
        if not (len(scalar) >= 2 and scalar[0] == scalar[-1] == '"'):
            raise ValueError(f"string field {key!r} is not double quoted")
        values[key] = unquote_scalar(scalar)
    return values


def check_agent_metadata(root: Path, checks: list[dict]) -> None:
    path = root / "agents/openai.yaml"
    try:
        values = parse_openai_interface(read_utf8(path))
    except (OSError, UnicodeError, ValueError) as exc:
        add_check(
            checks,
            "agent-metadata",
            "fail",
            str(exc),
            "Regenerate agents/openai.yaml with the official skill-creator generator.",
        )
        return
    required = {"display_name", "short_description", "default_prompt"}
    missing = sorted(required - values.keys())
    problems = []
    if missing:
        problems.append("missing: " + ", ".join(missing))
    short = values.get("short_description", "")
    if short and not 25 <= len(short) <= 64:
        problems.append(f"short_description length is {len(short)}, expected 25-64")
    prompt = values.get("default_prompt", "")
    if prompt and f"${EXPECTED_NAME}" not in prompt:
        problems.append(f"default_prompt does not mention ${EXPECTED_NAME}")
    add_check(
        checks,
        "agent-metadata",
        "fail" if problems else "pass",
        "; ".join(problems) if problems else "interface fields are quoted and aligned with the skill name",
        "Regenerate agents/openai.yaml with explicit interface values.",
    )


def check_contract_probes(root: Path, checks: list[dict]) -> None:
    probes = (
        ("SKILL.md", r"Default to non-self-drive", "default non-self-drive invariant"),
        ("SKILL.md", r"controlled browser", "controlled-browser invariant"),
        ("SKILL.md", r"row-local screenshot", "row-local evidence invariant"),
        ("SKILL.md", r"Three diagnostic layers", "diagnostic-layer separation"),
        ("SKILL.md", r"Resource router", "progressive-disclosure router"),
        (
            "references/transportation-and-connections.md",
            r"every daily transport leg",
            "per-leg Browser acquisition contract",
        ),
        (
            "references/transportation-and-connections.md",
            r"browser-verified=yes",
            "machine-readable transport evidence marker",
        ),
        (
            "references/output-contract.md",
            r"same (?:chronological )?(?:`行` row|table cell)",
            "row-local screenshot presentation contract",
        ),
        (
            "references/trip-workspace.md",
            r"research/source-register\.md",
            "unified source-register contract",
        ),
    )
    failures: list[str] = []
    for relative, pattern, label in probes:
        try:
            text = read_utf8(root / relative)
        except (OSError, UnicodeError):
            failures.append(f"{label} ({relative} unreadable)")
            continue
        if not re.search(pattern, text, flags=re.I):
            failures.append(f"{label} ({relative})")
    add_check(
        checks,
        "critical-contract-probes",
        "fail" if failures else "pass",
        "missing: " + "; ".join(failures) if failures else f"all {len(probes)} critical contracts are present",
        "Restore the invariant in its authoritative file rather than duplicating it elsewhere.",
    )


def run_command(command: list[str], timeout: int = 30) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=environment,
    )


def check_script_syntax_and_loading(root: Path, node: str | None, checks: list[dict]) -> None:
    syntax_failures: list[str] = []
    for script in sorted((root / "scripts").glob("*.py")):
        try:
            ast.parse(read_utf8(script), filename=str(script))
        except (OSError, UnicodeError, SyntaxError) as exc:
            syntax_failures.append(f"{script.name}: {exc}")
    add_check(
        checks,
        "python-syntax",
        "fail" if syntax_failures else "pass",
        "; ".join(syntax_failures) if syntax_failures else "all Python scripts parse",
        "Fix Python syntax before running the skill.",
    )

    load_failures: list[str] = []
    for relative in PYTHON_CLIS:
        try:
            proc = run_command([sys.executable, str(root / relative), "--help"])
        except (OSError, subprocess.SubprocessError) as exc:
            load_failures.append(f"{relative}: {exc}")
            continue
        if proc.returncode != 0:
            message = (proc.stderr or proc.stdout).strip().splitlines()
            load_failures.append(f"{relative}: {message[-1] if message else 'nonzero exit'}")
    add_check(
        checks,
        "python-cli-loading",
        "fail" if load_failures else "pass",
        "; ".join(load_failures) if load_failures else f"all {len(PYTHON_CLIS)} Python CLIs load and expose --help",
        "Remove import-time failures and keep each CLI dependency explicit.",
    )

    node_path = node or shutil.which("node")
    if not node_path:
        add_check(
            checks,
            "node-syntax",
            "warn",
            "Node.js was not found; render_guide_pdf.cjs syntax was not checked",
            "Pass --node with Node.js 18+ or use the host-bundled Node runtime.",
        )
        return
    try:
        proc = run_command([node_path, "--check", str(root / "scripts/render_guide_pdf.cjs")])
    except (OSError, subprocess.SubprocessError) as exc:
        add_check(checks, "node-syntax", "fail", str(exc), "Use a working Node.js 18+ runtime.")
        return
    detail = (proc.stderr or proc.stdout).strip()
    add_check(
        checks,
        "node-syntax",
        "pass" if proc.returncode == 0 else "fail",
        detail or f"{node_path}: render_guide_pdf.cjs parses",
        "Fix JavaScript syntax or use a working Node.js 18+ runtime.",
    )


def smoke_workspace(root: Path) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="travel-skill-doctor-") as temporary:
        workspace = Path(temporary)
        command = [
            sys.executable,
            str(root / "scripts/init_trip_workspace.py"),
            "--workspace",
            str(workspace),
            "--start-date",
            "2030-01-02",
            "--end-date",
            "2030-01-03",
            "--destination",
            "Doctor Test",
            "--travelers",
            "2",
            "--deliverables",
            "md",
        ]
        results = []
        for _ in range(2):
            proc = run_command(command)
            if proc.returncode != 0:
                return False, (proc.stderr or proc.stdout).strip()
            results.append(json.loads(proc.stdout))
        first = Path(results[0]["trip_root"])
        second = Path(results[1]["trip_root"])
        manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
        if first == second:
            return False, "collision-safe initialization reused the same root"
        if manifest.get("transport") != "non-self-drive":
            return False, "default transport is not non-self-drive"
        if manifest.get("traveler_driving") is not False or manifest.get("vehicles") != 0:
            return False, "non-self-drive manifest has an invalid driving/vehicle profile"
        if not (first / "research/source-register.md").is_file():
            return False, "source register was not created"
        return True, "non-self-drive defaults, manifest, source register, and collision suffix pass"


def smoke_budget(root: Path) -> tuple[bool, str]:
    payload = {
        "travelers": 2,
        "rooms": 1,
        "cars": 0,
        "reporting_currency": "CNY",
        "contingency": 20,
        "items": [
            {"name": "rail", "unit": "per_person", "quantity": 1, "low": 100, "high": 100},
            {"name": "taxi", "unit": "per_party", "quantity": 1, "low": 50, "high": 50},
            {"name": "hotel_hold", "unit": "deposit_only", "quantity": 1, "low": 200, "high": 200},
        ],
    }
    with tempfile.TemporaryDirectory(prefix="travel-skill-budget-") as temporary:
        input_path = Path(temporary) / "budget.json"
        input_path.write_text(json.dumps(payload), encoding="utf-8")
        proc = run_command([sys.executable, str(root / "scripts/audit_budget.py"), str(input_path)])
        if proc.returncode != 0:
            return False, (proc.stderr or proc.stdout).strip()
        result = json.loads(proc.stdout)
        if result["base"]["party_low"] != 250 or result["base"]["per_person_low"] != 125:
            return False, "base party/per-person arithmetic changed unexpectedly"
        if result["deposits_not_spend"]["party_low"] != 200:
            return False, "deposit separation changed unexpectedly"
        return True, "per-person, per-party, contingency, and deposit arithmetic pass"


def smoke_environment_browser_gate(root: Path) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="travel-skill-preflight-") as temporary:
        base = [
            sys.executable,
            str(root / "scripts/check_environment.py"),
            "--workspace",
            temporary,
            "--deliverables",
            "md",
        ]
        missing = run_command([*base, "--capabilities", "web"])
        if missing.returncode != 2:
            return False, "Markdown-only preflight did not block when Browser was absent"
        missing_report = json.loads(missing.stdout)
        if "host-browser" not in missing_report.get("missing_required", []):
            return False, "missing Browser was not reported as host-browser"
        present = run_command([*base, "--capabilities", "web,browser"])
        if present.returncode != 0:
            return False, (present.stderr or present.stdout).strip()
        present_report = json.loads(present.stdout)
        if "host-browser" in present_report.get("missing_required", []):
            return False, "declared Browser still failed the capability gate"
        return True, "Browser is required even for Markdown-only trips and passes when declared"


def smoke_validator_contract(root: Path) -> tuple[bool, str]:
    path = root / "scripts/validate_guide.py"
    module = types.ModuleType("travel_guide_validator_doctor")
    module.__file__ = str(path)
    exec(compile(read_utf8(path), str(path), "exec"), module.__dict__)
    fixture = """
## 每日食住行玩

| 时间 | 主题 | 活动内容 | 2人费用 |
|---|---|---|---:|
| 09:00-09:30 | 行 | D1-L1 酒店 A → 车站 B，地铁 1 号线，30 分钟，缓冲 10 分钟，低风险，打车备选，检索 2030-01-01，来源 TR-D1-L1-01。 <!-- transport-leg: id=D1-L1; mode=metro; evidence=official-transit+map; browser-verified=no --> | CNY 10 |
"""
    errors, metrics = module.validate_daily_travel_rows(fixture, "mainland-china")
    if metrics.get("transport_leg_rows") != 1:
        return False, "validator did not recognize the movement row"
    expected = ("lacks browser-verified=yes", "row-local transport screenshot")
    if not all(any(fragment in error for error in errors) for fragment in expected):
        return False, "validator no longer rejects missing Browser verification and row-local screenshot"
    return True, "validator rejects a movement row without Browser verification and row-local screenshot"


def run_smoke_tests(root: Path, checks: list[dict]) -> None:
    tests = (
        ("smoke-workspace", smoke_workspace),
        ("smoke-budget", smoke_budget),
        ("smoke-browser-gate", smoke_environment_browser_gate),
        ("smoke-validator-contract", smoke_validator_contract),
    )
    for check_id, function in tests:
        try:
            ok, detail = function(root)
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        add_check(
            checks,
            check_id,
            "pass" if ok else "fail",
            detail,
            "Repair the affected script or contract, then rerun the doctor.",
        )


def summarize(checks: list[dict]) -> dict[str, int]:
    return {
        status: sum(1 for check in checks if check["status"] == status)
        for status in ("pass", "warn", "fail")
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate this skill package and run offline deterministic smoke tests."
    )
    parser.add_argument(
        "--skill-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="skill directory; defaults to the parent of this script's directory",
    )
    parser.add_argument("--node", help="Node.js executable for JavaScript syntax checking")
    parser.add_argument("--skip-smoke", action="store_true", help="run static checks only")
    parser.add_argument("--strict", action="store_true", help="return nonzero for warnings as well as failures")
    parser.add_argument("--json", action="store_true", help="print the full JSON report")
    parser.add_argument("--output", type=Path, help="write the full JSON report to this path")
    parser.add_argument("--verbose", action="store_true", help="show passing checks in human output")
    args = parser.parse_args()

    root = args.skill_root.expanduser().resolve()
    checks: list[dict] = []
    if not root.is_dir():
        add_check(checks, "skill-root", "fail", f"not a directory: {root}")
    else:
        add_check(
            checks,
            "skill-root",
            "pass" if root.name == EXPECTED_NAME else "fail",
            str(root),
            f"Use a directory named {EXPECTED_NAME}.",
        )
        check_frontmatter_and_size(root, checks)
        check_resource_graph(root, checks)
        check_encoding_and_hygiene(root, checks)
        check_agent_metadata(root, checks)
        check_contract_probes(root, checks)
        check_script_syntax_and_loading(root, args.node, checks)
        if not args.skip_smoke:
            run_smoke_tests(root, checks)

    counts = summarize(checks)
    status = "FAIL" if counts["fail"] else ("WARN" if counts["warn"] else "PASS")
    report = {
        "schema_version": 1,
        "status": status,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "skill_root": str(root),
        "smoke_tests_run": not args.skip_smoke,
        "summary": counts,
        "checks": checks,
        "scope_note": "Package health only; run per-trip environment preflight and live Browser verification separately.",
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        try:
            args.output.write_text(payload, encoding="utf-8")
        except OSError as exc:
            print(f"doctor could not write report: {exc}", file=sys.stderr)
            return 2
    if args.json:
        print(payload, end="")
    else:
        print(
            f"{status}: {counts['pass']} passed, {counts['warn']} warnings, "
            f"{counts['fail']} failed"
        )
        for check in checks:
            if check["status"] == "pass" and not args.verbose:
                continue
            print(f"[{check['status'].upper()}] {check['id']}: {check['detail']}")
            if check["status"] != "pass" and check["remediation"]:
                print(f"  Fix: {check['remediation']}")
        print(report["scope_note"])

    if counts["fail"] or (args.strict and counts["warn"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
