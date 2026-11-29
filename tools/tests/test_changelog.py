import pytest

from devtools.changelog import ChangelogError, check_changelog, release_notes

VALID = """# Changelog

Intro text.

## [Unreleased]

### Added

- Something new.

## [0.2.0] - 2026-12-10

### Fixed

- A bug.

## [0.1.0] - 2026-12-01

### Added

- First release.
"""


def test_a_well_formed_changelog_matching_the_latest_release_has_no_errors() -> None:
    assert check_changelog(VALID, manifest_version="0.2.0") == []


def test_a_manifest_ahead_of_the_latest_release_is_the_upcoming_version() -> None:
    assert check_changelog(VALID, manifest_version="0.3.0") == []


def test_a_manifest_behind_the_latest_release_is_an_error() -> None:
    errors = check_changelog(VALID, manifest_version="0.1.0")
    assert errors == ["manifest version 0.1.0 is older than the latest release 0.2.0"]


def test_a_changelog_without_releases_accepts_any_manifest_version() -> None:
    text = "# Changelog\n\n## [Unreleased]\n\n### Added\n\n- Skeleton.\n"
    assert check_changelog(text, manifest_version="0.1.0") == []


def test_the_unreleased_section_must_come_first() -> None:
    text = "# Changelog\n\n## [0.1.0] - 2026-12-01\n\n- First.\n\n## [Unreleased]\n"
    assert "the first section must be '## [Unreleased]'" in check_changelog(
        text, manifest_version="0.1.0"
    )


def test_a_missing_unreleased_section_is_an_error() -> None:
    text = "# Changelog\n\n## [0.1.0] - 2026-12-01\n\n- First.\n"
    assert "the first section must be '## [Unreleased]'" in check_changelog(
        text, manifest_version="0.1.0"
    )


@pytest.mark.parametrize(
    "heading",
    ["## [0.1] - 2026-12-01", "## [0.1.0] 2026-12-01", "## [0.1.0] - 01/12/2026", "## 0.1.0"],
)
def test_a_malformed_release_heading_is_an_error(heading: str) -> None:
    text = f"# Changelog\n\n## [Unreleased]\n\n{heading}\n\n- First.\n"
    errors = check_changelog(text, manifest_version="0.1.0")
    assert f"malformed release heading: {heading!r}" in errors


def test_an_impossible_release_date_is_an_error() -> None:
    text = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0] - 2026-13-45\n\n- First.\n"
    errors = check_changelog(text, manifest_version="0.1.0")
    assert "malformed release heading: '## [0.1.0] - 2026-13-45'" in errors


def test_releases_must_be_in_descending_version_order() -> None:
    text = (
        "# Changelog\n\n## [Unreleased]\n\n"
        "## [0.1.0] - 2026-12-01\n\n- First.\n\n"
        "## [0.2.0] - 2026-12-10\n\n- Second.\n"
    )
    errors = check_changelog(text, manifest_version="0.2.0")
    assert "releases are not in descending order: 0.1.0 before 0.2.0" in errors


def test_versions_compare_numerically_not_as_text() -> None:
    text = (
        "# Changelog\n\n## [Unreleased]\n\n"
        "## [0.10.0] - 2026-12-10\n\n- Tenth.\n\n"
        "## [0.9.0] - 2026-12-01\n\n- Ninth.\n"
    )
    assert check_changelog(text, manifest_version="0.10.0") == []


def test_release_notes_return_the_body_of_the_requested_section() -> None:
    assert release_notes(VALID, "0.2.0") == "### Fixed\n\n- A bug."


def test_release_notes_for_a_missing_version_raise() -> None:
    with pytest.raises(ChangelogError, match=r"no '## \[0\.9\.0\]' section"):
        release_notes(VALID, "0.9.0")


def test_release_notes_for_an_empty_section_raise() -> None:
    text = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0] - 2026-12-01\n\n"
    with pytest.raises(ChangelogError, match=r"section 0\.1\.0 is empty"):
        release_notes(text, "0.1.0")


def test_a_manifest_version_that_is_not_semver_is_an_error() -> None:
    assert check_changelog(VALID, manifest_version="1.0") == [
        "manifest version '1.0' is not MAJOR.MINOR.PATCH"
    ]
