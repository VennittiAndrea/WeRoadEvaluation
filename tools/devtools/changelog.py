"""Validate Keep a Changelog files and extract release notes."""

import itertools
import re
from dataclasses import dataclass
from datetime import date

UNRELEASED_HEADING = "## [Unreleased]"
_RELEASE_HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$")
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")

type Version = tuple[int, int, int]


class ChangelogError(Exception):
    """A changelog lacks what a release needs."""


@dataclass(frozen=True)
class _Section:
    heading: str
    body: str


def parse_version(text: str) -> Version:
    """Return ``MAJOR.MINOR.PATCH`` as a tuple of integers.

    Raises:
        ValueError: ``text`` is not of the form ``MAJOR.MINOR.PATCH``.
    """
    if not _SEMVER.match(text):
        msg = f"{text!r} is not MAJOR.MINOR.PATCH"
        raise ValueError(msg)
    major, minor, patch = (int(part) for part in text.split("."))
    return major, minor, patch


def _sections(text: str) -> list[_Section]:
    sections: list[_Section] = []
    heading: str | None = None
    body: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if heading is not None:
                sections.append(_Section(heading, "\n".join(body).strip()))
            heading, body = line.rstrip(), []
        elif heading is not None:
            body.append(line)
    if heading is not None:
        sections.append(_Section(heading, "\n".join(body).strip()))
    return sections


def _release_version(heading: str) -> str | None:
    match = _RELEASE_HEADING.match(heading)
    if match is None:
        return None
    try:
        date.fromisoformat(match.group(2))
    except ValueError:
        return None
    return match.group(1)


def check_changelog(text: str, *, manifest_version: str) -> list[str]:
    """Return every problem found in a changelog, or an empty list.

    The manifest version may equal the latest release or be newer (the
    upcoming version); it must never be older.
    """
    sections = _sections(text)
    errors: list[str] = []
    if not sections or sections[0].heading != UNRELEASED_HEADING:
        errors.append(f"the first section must be {UNRELEASED_HEADING!r}")

    releases: list[str] = []
    for section in sections:
        if section.heading == UNRELEASED_HEADING:
            continue
        version = _release_version(section.heading)
        if version is None:
            errors.append(f"malformed release heading: {section.heading!r}")
        else:
            releases.append(version)

    for newer, older in itertools.pairwise(releases):
        if parse_version(newer) <= parse_version(older):
            errors.append(f"releases are not in descending order: {newer} before {older}")

    try:
        manifest = parse_version(manifest_version)
    except ValueError as error:
        errors.append(f"manifest version {error}")
    else:
        if releases and manifest < parse_version(releases[0]):
            errors.append(
                f"manifest version {manifest_version} is older than the latest release "
                f"{releases[0]}"
            )
    return errors


def release_notes(text: str, version: str) -> str:
    """Return the body of the ``## [version]`` section.

    Raises:
        ChangelogError: the section is missing or empty.
    """
    for section in _sections(text):
        if _release_version(section.heading) == version:
            if not section.body:
                msg = f"section {version} is empty"
                raise ChangelogError(msg)
            return section.body
    msg = f"no '## [{version}]' section"
    raise ChangelogError(msg)
