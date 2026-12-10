"""Lightweight CLI to audit open-source repository readiness."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
README_NAMES = ("README.md", "README.rst", "README.txt", "README")
LICENSE_NAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")
TEST_DIR_NAMES = ("tests", "test", "__tests__", "spec")


@dataclass(frozen=True)
class CheckResult:
    """Single repository readiness check."""

    name: str
    passed: bool
    detail: str


def _find_first_existing(root: Path, candidates: Iterable[str]) -> Path | None:
    for name in candidates:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None


def _has_tests(root: Path) -> tuple[bool, str]:
    for dir_name in TEST_DIR_NAMES:
        test_dir = root / dir_name
        if test_dir.is_dir():
            files = [
                p
                for p in test_dir.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
            ]
            if files:
                return True, f"Found {len(files)} file(s) in {dir_name}/"

    test_files = [
        p
        for p in root.rglob("*")
        if p.is_file()
        and ".git" not in p.parts
        and "__pycache__" not in p.parts
        and p.suffix != ".pyc"
        and (p.name.startswith("test_") or ".test." in p.name or ".spec." in p.name)
    ]
    if test_files:
        return True, f"Found {len(test_files)} test file(s)"
    return False, "No test directory or test files found"


def _find_broken_markdown_links(readme_path: Path, root: Path) -> list[str]:
    text = readme_path.read_text(encoding="utf-8", errors="replace")
    broken: list[str] = []
    for raw_target in LINK_RE.findall(text):
        target = raw_target.strip().split("#", 1)[0].split("?", 1)[0]
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        resolved = (readme_path.parent / target).resolve()
        try:
            resolved.relative_to(root.resolve())
        except ValueError:
            broken.append(raw_target)
            continue
        if not resolved.exists():
            broken.append(raw_target)
    return broken


def audit_repository(repo_path: Path) -> dict[str, object]:
    """Run readiness checks against ``repo_path`` and return a structured report."""
    root = repo_path.resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Directory does not exist: {root}")

    checks: list[CheckResult] = []

    readme = _find_first_existing(root, README_NAMES)
    if readme is not None:
        non_empty = readme.stat().st_size > 0
        checks.append(
            CheckResult(
                name="readme",
                passed=non_empty,
                detail=f"Found {readme.name}" if non_empty else f"{readme.name} is empty",
            )
        )
        broken = _find_broken_markdown_links(readme, root)
        checks.append(
            CheckResult(
                name="readme_links",
                passed=len(broken) == 0,
                detail="All local Markdown links resolve"
                if not broken
                else f"Broken local links: {', '.join(broken)}",
            )
        )
    else:
        checks.append(CheckResult(name="readme", passed=False, detail="Missing README file"))
        checks.append(
            CheckResult(name="readme_links", passed=False, detail="Skipped (no README)")
        )

    license_file = _find_first_existing(root, LICENSE_NAMES)
    checks.append(
        CheckResult(
            name="license",
            passed=license_file is not None and license_file.stat().st_size > 0,
            detail=f"Found {license_file.name}" if license_file else "Missing LICENSE file",
        )
    )

    gitignore = root / ".gitignore"
    checks.append(
        CheckResult(
            name="gitignore",
            passed=gitignore.is_file(),
            detail="Found .gitignore" if gitignore.is_file() else "Missing .gitignore",
        )
    )

    tests_ok, tests_detail = _has_tests(root)
    checks.append(CheckResult(name="tests", passed=tests_ok, detail=tests_detail))

    passed_count = sum(1 for item in checks if item.passed)
    return {
        "path": str(root),
        "score": f"{passed_count}/{len(checks)}",
        "all_passed": passed_count == len(checks),
        "checks": [asdict(item) for item in checks],
    }


def _format_text(report: dict[str, object]) -> str:
    lines = [f"Repository: {report['path']}", f"Score: {report['score']}"]
    for item in report["checks"]:  # type: ignore[index]
        marker = "PASS" if item["passed"] else "FAIL"
        lines.append(f"[{marker}] {item['name']}: {item['detail']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Audit an open-source repository for README, LICENSE, .gitignore, and tests."
    )
    parser.add_argument("path", nargs="?", default=".", help="Path to repository root")
    parser.add_argument("--json", action="store_true", help="Output report as JSON")
    args = parser.parse_args(argv)

    try:
        report = audit_repository(Path(args.path))
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(_format_text(report))

    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
