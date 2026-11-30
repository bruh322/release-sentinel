from __future__ import annotations

import json
import re
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CheckResult:
    """One release preflight result."""

    name: str
    passed: bool
    message: str


def normalize_tag(tag: str) -> str:
    """Remove one conventional leading ``v`` from a version tag."""
    if len(tag) > 1 and tag[0] == "v" and tag[1].isdigit():
        return tag[1:]
    return tag


def load_static_versions(project_path: Path) -> dict[str, str]:
    """Return supported static versions found in common package manifests."""
    versions: dict[str, str] = {}

    pyproject_path = project_path / "pyproject.toml"
    if pyproject_path.exists():
        with pyproject_path.open("rb") as file:
            pyproject: dict[str, Any] = tomllib.load(file)
        project = pyproject.get("project", {})
        poetry = pyproject.get("tool", {}).get("poetry", {})
        version = project.get("version") or poetry.get("version")
        if isinstance(version, str) and version.strip():
            versions["pyproject.toml"] = version.strip()

    package_json_path = project_path / "package.json"
    if package_json_path.exists():
        package_json = json.loads(package_json_path.read_text(encoding="utf-8"))
        version = package_json.get("version") if isinstance(package_json, dict) else None
        if isinstance(version, str) and version.strip():
            versions["package.json"] = version.strip()

    cargo_path = project_path / "Cargo.toml"
    if cargo_path.exists():
        with cargo_path.open("rb") as file:
            cargo: dict[str, Any] = tomllib.load(file)
        version = cargo.get("package", {}).get("version")
        if isinstance(version, str) and version.strip():
            versions["Cargo.toml"] = version.strip()

    return versions


def has_release_notes(changelog_text: str, version: str) -> bool:
    """Return whether a changelog has a non-empty section for ``version``."""
    heading = re.compile(
        rf"^##\s+\[?{re.escape(version)}\]?(?:\s+[-(].*)?\s*$",
        re.IGNORECASE,
    )
    lines = changelog_text.splitlines()
    for index, line in enumerate(lines):
        if not heading.match(line.strip()):
            continue
        section: list[str] = []
        for following in lines[index + 1 :]:
            if re.match(r"^##\s+", following):
                break
            section.append(following)
        text = re.sub(r"<!--.*?-->", "", "\n".join(section), flags=re.DOTALL)
        meaningful_lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip() and not re.match(r"^#{1,6}(?:\s+|$)", line.strip())
        ]
        return bool(meaningful_lines)
    return False


def inspect_release(
    project_path: Path,
    tag: str,
    changelog_path: str = "CHANGELOG.md",
) -> list[CheckResult]:
    """Check static package versions and release notes for a tag."""
    project_path = project_path.resolve()
    expected_version = normalize_tag(tag.strip())
    versions = load_static_versions(project_path)
    results: list[CheckResult] = []

    if not expected_version:
        return [CheckResult("tag", False, "A release tag is required.")]

    if not versions:
        results.append(
            CheckResult(
                "version-manifest",
                False,
                "No static version was found in pyproject.toml, package.json, or Cargo.toml.",
            )
        )
    else:
        results.append(
            CheckResult(
                "version-manifest",
                True,
                "Found static version metadata in " + ", ".join(versions),
            )
        )
        mismatches = {
            name: version
            for name, version in versions.items()
            if version != expected_version
        }
        if mismatches:
            details = ", ".join(f"{name}={version}" for name, version in mismatches.items())
            results.append(
                CheckResult(
                    "tag-version",
                    False,
                    f"Tag {tag!r} resolves to {expected_version!r}; mismatched manifest versions: {details}.",
                )
            )
        else:
            results.append(
                CheckResult(
                    "tag-version",
                    True,
                    f"Tag {tag!r} matches version {expected_version} in every detected manifest.",
                )
            )

    changelog = (project_path / changelog_path).resolve()
    try:
        changelog.relative_to(project_path)
    except ValueError:
        results.append(
            CheckResult("changelog", False, "The changelog path must stay inside the project directory.")
        )
        return results

    if not changelog.is_file():
        results.append(
            CheckResult("changelog", False, f"Changelog file not found: {changelog_path}.")
        )
    elif has_release_notes(changelog.read_text(encoding="utf-8"), expected_version):
        results.append(
            CheckResult(
                "changelog",
                True,
                f"Found a non-empty changelog section for {expected_version} in {changelog_path}.",
            )
        )
    else:
        results.append(
            CheckResult(
                "changelog",
                False,
                f"No non-empty level-two changelog section found for {expected_version} in {changelog_path}.",
            )
        )

    return results


def results_as_json(results: list[CheckResult]) -> str:
    """Serialize checks in a stable, machine-readable shape."""
    return json.dumps(
        {
            "passed": bool(results) and all(result.passed for result in results),
            "checks": [asdict(result) for result in results],
        },
        indent=2,
    )

