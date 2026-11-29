import re
from pathlib import Path

import pytest

from devtools.release import ReleaseError, find_packages, parse_release_tag, verify_release


def _package(root: Path, name: str, version: str, changelog: str) -> None:
    directory = root / "packages" / name
    directory.mkdir(parents=True)
    (directory / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n'
    )
    (directory / "CHANGELOG.md").write_text(changelog)


RELEASED = "# Changelog\n\n## [Unreleased]\n\n## [0.2.0] - 2026-12-10\n\n### Added\n\n- X.\n"


def test_packages_are_discovered_with_their_manifest_version(tmp_path: Path) -> None:
    _package(tmp_path, "pkg-b", "0.2.0", RELEASED)
    _package(tmp_path, "pkg-a", "0.1.0", RELEASED)
    packages = find_packages(tmp_path)
    assert [(p.name, p.version) for p in packages] == [("pkg-a", "0.1.0"), ("pkg-b", "0.2.0")]


@pytest.mark.parametrize(
    ("tag", "expected"),
    [("weroad-catalog-v0.2.0", ("weroad-catalog", "0.2.0")), ("pkg-v1.10.3", ("pkg", "1.10.3"))],
)
def test_a_release_tag_names_the_package_and_its_version(
    tag: str, expected: tuple[str, str]
) -> None:
    assert parse_release_tag(tag) == expected


@pytest.mark.parametrize("tag", ["v0.2.0", "pkg-0.2.0", "pkg-v0.2", "pkg-v0.2.0-rc1"])
def test_a_malformed_release_tag_is_rejected(tag: str) -> None:
    with pytest.raises(ReleaseError, match="not a release tag"):
        parse_release_tag(tag)


def test_a_consistent_release_returns_its_notes(tmp_path: Path) -> None:
    _package(tmp_path, "pkg-a", "0.2.0", RELEASED)
    assert verify_release(tmp_path, "pkg-a-v0.2.0") == "### Added\n\n- X."


def test_a_tag_for_an_unknown_package_is_rejected(tmp_path: Path) -> None:
    _package(tmp_path, "pkg-a", "0.2.0", RELEASED)
    with pytest.raises(ReleaseError, match="no package named 'pkg-z'"):
        verify_release(tmp_path, "pkg-z-v0.2.0")


def test_a_tag_that_differs_from_the_manifest_version_is_rejected(tmp_path: Path) -> None:
    _package(tmp_path, "pkg-a", "0.3.0", RELEASED)
    with pytest.raises(
        ReleaseError, match=re.escape("tag version 0.2.0 differs from the manifest 0.3.0")
    ):
        verify_release(tmp_path, "pkg-a-v0.2.0")


def test_a_tag_without_a_changelog_section_is_rejected(tmp_path: Path) -> None:
    _package(tmp_path, "pkg-a", "0.3.0", RELEASED)
    with pytest.raises(ReleaseError, match=r"no '## \[0\.3\.0\]' section"):
        verify_release(tmp_path, "pkg-a-v0.3.0")
