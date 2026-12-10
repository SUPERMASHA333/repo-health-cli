"""Unit tests for repo_health."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from repo_health import audit_repository, main


class AuditRepositoryTests(unittest.TestCase):
    def test_complete_repo_passes_all_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n\nSee [license](LICENSE).\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
            tests_dir = root / "tests"
            tests_dir.mkdir()
            (tests_dir / "test_demo.py").write_text("def test_ok(): pass\n", encoding="utf-8")

            report = audit_repository(root)
            self.assertTrue(report["all_passed"])
            self.assertEqual(report["score"], "5/5")

    def test_broken_readme_link_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n\nMissing [doc](docs/missing.md).\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT\n", encoding="utf-8")
            (root / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
            (root / "test_app.py").write_text("pass\n", encoding="utf-8")

            report = audit_repository(root)
            self.assertFalse(report["all_passed"])
            checks = {c["name"]: c for c in report["checks"]}  # type: ignore[index]
            self.assertFalse(checks["readme_links"]["passed"])
            self.assertIn("docs/missing.md", checks["readme_links"]["detail"])

    def test_missing_directory_returns_exit_code_2(self) -> None:
        code = main(["nonexistent-directory-12345"])
        self.assertEqual(code, 2)

    def test_json_output_mode_succeeds_on_valid_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Sample\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT\n", encoding="utf-8")
            (root / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
            (root / "test_sample.py").write_text("pass\n", encoding="utf-8")

            import io
            from contextlib import redirect_stdout

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main([str(root), "--json"])
            self.assertEqual(code, 0)
            parsed = json.loads(buf.getvalue())
            self.assertTrue(parsed["all_passed"])


if __name__ == "__main__":
    unittest.main()
