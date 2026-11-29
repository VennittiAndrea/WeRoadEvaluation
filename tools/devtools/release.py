"""Discover workspace packages and verify release tags against them."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from devtools.changelog import ChangelogError, release_notes

_RELEASE_TAG = re.compile(r"^(?P<name>[a-z0-9]+(?:-[a-z0-9]+)*)-v(?P<version>\d+\.\d+\.\d+)$")


class ReleaseError(Exception):
    """A release tag does not match the repository state."""


@dataclass(frozen=True)
class PackageInfo:
    """A workspace package as described by its manifest."""

    name: str
    directory: Path
    version: str

    @property
    def changelog(self) -> Path:
        """Path of the package's ``CHANGELOG.md``."""
        return self.directory / "CHANGELOG.md"


def find_packages(root: Path) -> list[PackageInfo]:
    """Return the packages under ``root/packages``, sorted by name."""
    packages = []
    for manifest in (root / "packages").glob("*/pyproject.toml"):
        project = tomllib.loads(manifest.read_text(encoding="utf-8"))["project"]
        packages.append(PackageInfo(project["name"], manifest.parent, project["version"]))
    return sorted(packages, key=lambda package: package.name)


def parse_release_tag(tag: str) -> tuple[str, str]:
    """Split ``<package>-v<MAJOR.MINOR.PATCH>`` into package name and version.

    Raises:
        ReleaseError: ``tag`` does not have that form.
    """
    match = _RELEASE_TAG.match(tag)
    if match is None:
        msg = f"{tag!r} is not a release tag (<package>-v<MAJOR.MINOR.PATCH>)"
        raise ReleaseError(msg)
    return match["name"], match["version"]


def verify_release(root: Path, tag: str) -> str:
    """Check that ``tag`` matches a package manifest and changelog; return the notes.

    Raises:
        ReleaseError: the tag, the manifest and the changelog disagree.
    """
    name, version = parse_release_tag(tag)
    package = next((p for p in find_packages(root) if p.name == name), None)
    if package is None:
        msg = f"no package named {name!r}"
        raise ReleaseError(msg)
    if package.version != version:
        msg = f"tag version {version} differs from the manifest {package.version}"
        raise ReleaseError(msg)
    try:
        return release_notes(package.changelog.read_text(encoding="utf-8"), version)
    except ChangelogError as error:
        raise ReleaseError(str(error)) from error
