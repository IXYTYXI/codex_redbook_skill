#!/usr/bin/env python3
"""Offline packaging validation for the xhs-scraper Codex skill."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
PROJECT = SKILL_ROOT / "assets" / "project"

REQUIRED = [
    "SKILL.md",
    "agents/openai.yaml",
    "references/setup.md",
    "references/configuration.md",
    "references/operations.md",
    "assets/project/main.py",
    "assets/project/scrape_all.py",
    "assets/project/requirements.txt",
    "assets/project/.env.example",
]

FORBIDDEN = [
    "assets/project/.env",
    "assets/project/cookies.json",
    "assets/project/xhs-cookies.json",
]


def fail(message: str) -> int:
    print(f"[FAIL] {message}")
    return 1


def main() -> int:
    for rel in REQUIRED:
        if not (SKILL_ROOT / rel).exists():
            return fail(f"Missing required file: {rel}")

    for rel in FORBIDDEN:
        if (SKILL_ROOT / rel).exists():
            return fail(f"Secret/runtime file must not be packaged: {rel}")

    pycache = list(PROJECT.rglob("__pycache__"))
    pyc = list(PROJECT.rglob("*.pyc"))
    if pycache or pyc:
        return fail("Packaged project contains __pycache__ or .pyc files")

    for py_file in PROJECT.rglob("*.py"):
        try:
            ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        except SyntaxError as exc:
            return fail(f"Python syntax check failed for {py_file}: {exc}")

    result = subprocess.run(
        [sys.executable, "main.py", "check"],
        cwd=PROJECT,
        text=True,
        capture_output=True,
        check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        return fail("Bundled project smoke test failed")

    if "xhs-scraper scaffold OK" not in result.stdout:
        return fail("Smoke test output did not contain expected success marker")

    print("[OK] xhs-scraper skill package is valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
