from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from release_sentinel.checks import (
    has_release_notes,
    inspect_release,
    normalize_tag,
    results_as_json,
)


class ReleaseCheckTests(unittest.TestCase):
    def make_project(self, root: Path, version: str = "1.2.3") -> None:
        (root / "pyproject.toml").write_text(
            f'[project]\nname = "example"\nversion = "{version}"\n',
            encoding="utf-8",
        )
        (root / "CHANGELOG.md").write_text(
            f"# Changelog\n\n## [{version}] - 2026-11-30\n\n- First release.\n",
            encoding="utf-8",
        )

    def test_normalize_tag_removes_one_leading_v(self) -> None:
        self.assertEqual(normalize_tag("v1.2.3"), "1.2.3")
        self.assertEqual(normalize_tag("1.2.3"), "1.2.3")
        self.assertEqual(normalize_tag("version-1.2.3"), "version-1.2.3")

    def test_matching_tag_and_changelog_pass(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_project(root)

            results = inspect_release(root, "v1.2.3")

        self.assertTrue(all(result.passed for result in results))

    def test_manifest_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_project(root, version="1.2.2")

            results = inspect_release(root, "v1.2.3")

        tag_check = next(result for result in results if result.name == "tag-version")
        self.assertFalse(tag_check.passed)

    def test_changelog_comment_does_not_count_as_release_notes(self) -> None:
        self.assertFalse(has_release_notes("## [1.2.3]\n\n<!-- draft -->\n", "1.2.3"))

    def test_changelog_subheading_alone_does_not_count_as_release_notes(self) -> None:
        self.assertFalse(has_release_notes("## [1.2.3]\n\n### Fixed\n", "1.2.3"))

    def test_changelog_heading_must_match_exact_version(self) -> None:
        self.assertFalse(has_release_notes("## [1.2.30]\n\n- Notes\n", "1.2.3"))

    def test_changelog_section_stops_at_next_release(self) -> None:
        text = "## [Unreleased]\n\n## [1.2.3]\n\n## [1.2.2]\n\n- Older note\n"
        self.assertFalse(has_release_notes(text, "1.2.3"))

    def test_changelog_path_cannot_escape_project(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            results = inspect_release(Path(directory), "v1.2.3", "../CHANGELOG.md")

        changelog_check = next(result for result in results if result.name == "changelog")
        self.assertFalse(changelog_check.passed)
        self.assertIn("inside the project", changelog_check.message)

    def test_json_output_has_summary_and_check_details(self) -> None:
        payload = json.loads(results_as_json([]))
        self.assertFalse(payload["passed"])
        self.assertEqual(payload["checks"], [])


if __name__ == "__main__":
    unittest.main()
