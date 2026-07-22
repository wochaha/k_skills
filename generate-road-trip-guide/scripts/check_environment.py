#!/usr/bin/env python3
"""Preflight local runtimes and host capabilities for multimodal travel artifacts."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


MIN_FREE_BYTES = 1024**3
CJK_FONT_HINTS = (
    "pingfang",
    "notosanscjk",
    "noto sans cjk",
    "microsoft yahei",
    "msyh",
    "simhei",
    "simsun",
    "wenquanyi",
    "sourcehansans",
    "source han sans",
    "stheiti",
    "hiragino sans gb",
    "songti",
    "kaiti",
)
FONT_DIRS = (
    Path("/System/Library/Fonts"),
    Path("/Library/Fonts"),
    Path.home() / "Library/Fonts",
    Path("/usr/share/fonts"),
    Path.home() / ".local/share/fonts",
    Path("C:/Windows/Fonts"),
)
KNOWN_DELIVERABLES = {"md", "xlsx", "pdf", "docx", "maps", "images", "zip"}
KNOWN_CAPABILITIES = {
    "web",
    "browser",
    "downloads",
    "spreadsheet",
    "document",
    "computer-use",
}


def csv_set(value: str) -> set[str]:
    return {part.strip().lower() for part in value.split(",") if part.strip()}


def command_version(executable: str | None) -> tuple[bool, str]:
    if not executable:
        return False, "not found"
    try:
        proc = subprocess.run(
            [executable, "--version"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    output = (proc.stdout or proc.stderr).strip().splitlines()
    return proc.returncode == 0, output[0] if output else f"exit {proc.returncode}"


def find_browser(explicit: str | None) -> str | None:
    candidates = [
        explicit,
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("microsoft-edge"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def find_cjk_font() -> str | None:
    for directory in FONT_DIRS:
        if not directory.exists():
            continue
        try:
            for path in directory.rglob("*"):
                if path.is_file() and any(hint in path.name.lower() for hint in CJK_FONT_HINTS):
                    return str(path)
        except OSError:
            continue
    return None


def add_check(
    checks: list[dict],
    check_id: str,
    status: str,
    required: bool,
    detail: str,
    remediation: str = "",
) -> None:
    checks.append(
        {
            "id": check_id,
            "status": status,
            "required": required,
            "detail": detail,
            "remediation": remediation,
        }
    )


def parse_major(version_text: str) -> int | None:
    match = re.search(r"(?:v|version\s+)?(\d+)", version_text, flags=re.I)
    return int(match.group(1)) if match else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", choices=("auto", "codex", "claude-code", "other"), default="auto")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--deliverables", default="md,xlsx,pdf,maps,images")
    parser.add_argument("--capabilities", default="")
    parser.add_argument("--node", help="explicit Node.js executable")
    parser.add_argument("--browser", help="explicit Chrome/Chromium executable")
    parser.add_argument("--output", type=Path, help="optional JSON report path")
    args = parser.parse_args()

    deliverables = csv_set(args.deliverables)
    capabilities = csv_set(args.capabilities)
    unknown_deliverables = sorted(deliverables - KNOWN_DELIVERABLES)
    unknown_capabilities = sorted(capabilities - KNOWN_CAPABILITIES)
    checks: list[dict] = []

    if unknown_deliverables:
        add_check(checks, "deliverables", "fail", True, f"unknown: {', '.join(unknown_deliverables)}")
    if unknown_capabilities:
        add_check(checks, "capabilities", "fail", True, f"unknown: {', '.join(unknown_capabilities)}")

    workspace = args.workspace.expanduser().resolve()
    writable = False
    workspace_detail = str(workspace)
    try:
        if not workspace.is_dir():
            raise OSError("workspace directory does not exist")
        with tempfile.NamedTemporaryFile(prefix=".travel-guide-preflight-", dir=workspace, delete=True):
            writable = True
    except OSError as exc:
        workspace_detail = f"{workspace}: {exc}"
    add_check(
        checks,
        "workspace-write",
        "pass" if writable else "fail",
        True,
        workspace_detail,
        "Grant read/write access to the selected task workspace.",
    )

    python_ok = sys.version_info >= (3, 10)
    add_check(
        checks,
        "python",
        "pass" if python_ok else "fail",
        True,
        f"{sys.executable} ({sys.version.split()[0]})",
        "Use Python 3.10 or newer, preferably the host-bundled runtime.",
    )

    node_required = (
        ("pdf" in deliverables and "document" not in capabilities)
        or ("xlsx" in deliverables and "spreadsheet" not in capabilities)
        or ("docx" in deliverables and "document" not in capabilities)
    )
    node = args.node or shutil.which("node")
    node_ok, node_version = command_version(node)
    node_major = parse_major(node_version) if node_ok else None
    node_ok = bool(node_ok and node_major is not None and node_major >= 18)
    add_check(
        checks,
        "node",
        "pass" if node_ok else ("fail" if node_required else "info"),
        node_required,
        f"{node or 'not found'} ({node_version})",
        "Use Node.js 18 or newer, preferably the host-bundled runtime.",
    )

    browser_required = (
        ("pdf" in deliverables and "document" not in capabilities)
        or ("browser" not in capabilities and "computer-use" in capabilities)
    )
    browser_path = find_browser(args.browser)
    add_check(
        checks,
        "local-browser",
        "pass" if browser_path else ("fail" if browser_required else "info"),
        browser_required,
        browser_path or "no local Chrome/Chromium executable found",
        "Install or expose Chrome/Chromium, or provide a tested document/PDF tool.",
    )

    cjk_required = bool({"pdf", "docx"} & deliverables) and "document" not in capabilities
    cjk_font = find_cjk_font()
    add_check(
        checks,
        "cjk-font",
        "pass" if cjk_font else ("fail" if cjk_required else "info"),
        cjk_required,
        cjk_font or "no recognized CJK font file found",
        "Install a CJK font such as PingFang, Noto Sans CJK or Microsoft YaHei.",
    )

    try:
        free_bytes = shutil.disk_usage(workspace).free
    except OSError:
        free_bytes = 0
    add_check(
        checks,
        "free-disk",
        "pass" if free_bytes >= MIN_FREE_BYTES else "warn",
        False,
        f"{free_bytes / 1024**3:.2f} GiB free",
        "Free at least 1 GiB for images, screenshots and rendered QA pages.",
    )

    capability_requirements = {
        "web": True,
        # Browser verification is a guide-level invariant, not a format option.
        # A Markdown-only guide still contains transport rows and screenshots.
        "browser": True,
        "downloads": "images" in deliverables,
        "spreadsheet": "xlsx" in deliverables,
        "document": "docx" in deliverables,
    }
    for capability, required in capability_requirements.items():
        if not required:
            continue
        present = capability in capabilities or (capability == "web" and "browser" in capabilities)
        if capability == "browser" and "computer-use" in capabilities and browser_path:
            present = True
        add_check(
            checks,
            f"host-{capability}",
            "pass" if present else "fail",
            True,
            "declared available" if present else "not declared by host capability inventory",
            f"Enable or install a tested {capability} capability for the host platform.",
        )

    if "computer-use" in capabilities:
        add_check(checks, "host-computer-use", "pass", False, "available; use only on demand")
    else:
        add_check(
            checks,
            "host-computer-use",
            "info",
            False,
            "not declared; acceptable while Browser covers required visual interaction",
            "Enable only if a required desktop/UI step cannot be completed through Browser.",
        )

    if "zip" in deliverables:
        for command in ("zip", "unzip"):
            present = bool(shutil.which(command))
            add_check(
                checks,
                command,
                "pass" if present else "fail",
                True,
                shutil.which(command) or "not found",
                f"Install or expose {command} before packaging.",
            )

    required_failures = [check for check in checks if check["required"] and check["status"] == "fail"]
    warnings = [check for check in checks if check["status"] == "warn"]
    status = "BLOCKED" if required_failures else ("DEGRADED" if warnings else "PASS")
    report = {
        "status": status,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "platform": args.platform,
        "workspace": str(workspace),
        "deliverables": sorted(deliverables),
        "declared_capabilities": sorted(capabilities),
        "checks": checks,
        "missing_required": [check["id"] for check in required_failures],
        "warnings": [check["id"] for check in warnings],
        "computer_use_needed": bool(
            "browser" not in capabilities
            and "computer-use" in capabilities
            and browser_path
        ),
        "note": (
            "Browser is mandatory for every trip, including Markdown-only delivery. "
            "Declared host capabilities still require the live smoke tests in "
            "references/environment-preflight.md."
        ),
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 2 if status == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
