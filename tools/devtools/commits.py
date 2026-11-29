"""Check commit titles and the "changelog line in the same commit" rule."""

import re
import subprocess
from pathlib import Path

TYPES = (
    "feat", "fix", "refactor", "test", "docs", "chore",
    "perf", "ci", "build", "release", "revert",
)  # fmt: skip
TYPES_NEEDING_CHANGELOG = frozenset({"feat", "fix", "perf"})
MAX_TITLE_LENGTH = 72
FIXUP_PREFIXES = ("fixup! ", "squash! ", "amend! ")

_TITLE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9-]+)\))?(?P<breaking>!)?: (?P<summary>.+)$"
)
_PACKAGE_SOURCE = re.compile(r"^packages/(?P<package>[^/]+)/src/")


def check_commit_title(title: str, *, allow_fixup: bool = False) -> str | None:
    """Return why ``title`` breaks the Conventional Commits rules, or ``None``.

    ``allow_fixup`` accepts the ``fixup!``/``squash!``/``amend!`` titles that
    ``git commit --fixup`` creates; they are allowed locally, never on ``main``.
    """
    if allow_fixup and title.startswith(FIXUP_PREFIXES):
        return None
    if not title:
        return "commit title is empty"
    if len(title) > MAX_TITLE_LENGTH:
        return f"title is {len(title)} characters long; the limit is {MAX_TITLE_LENGTH}"
    match = _TITLE.match(title)
    if match is None or match["type"] not in TYPES:
        return f"title must start with '<type>[(scope)][!]: ' where <type> is one of {TYPES}"
    return _summary_problem(match["summary"])


def _summary_problem(summary: str) -> str | None:
    if not (summary[0].islower() or summary[0].isdigit()):
        return "summary must start with a lower-case letter or a digit"
    if summary.endswith("."):
        return "title must not end with a period"
    return None


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(  # noqa: S603 - fixed git command, arguments are not shell-parsed
        ["git", "-C", str(repo), *args],  # noqa: S607 - git is resolved from PATH by design
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def commit_titles(repo: Path, base: str, head: str) -> list[tuple[str, str]]:
    """Return ``(short sha, title)`` for each commit in ``base..head``, oldest first."""
    log = _git(repo, "log", "--reverse", "--format=%h%x00%s", f"{base}..{head}")
    return [tuple(line.split("\0", 1)) for line in log.splitlines()]  # type: ignore[misc]


def missing_changelog_entries(repo: Path, base: str, head: str) -> list[str]:
    """Report ``feat``/``fix``/``perf`` commits that change a package without its changelog."""
    errors: list[str] = []
    for short_sha, title in commit_titles(repo, base, head):
        match = _TITLE.match(title)
        if match is None or match["type"] not in TYPES_NEEDING_CHANGELOG:
            continue
        files = set(_git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", short_sha)
                    .splitlines())  # fmt: skip
        packages = sorted(
            {m["package"] for path in files if (m := _PACKAGE_SOURCE.match(path)) is not None}
        )
        errors.extend(
            f"{short_sha} {title}: changes packages/{package}/src but not "
            f"packages/{package}/CHANGELOG.md"
            for package in packages
            if f"packages/{package}/CHANGELOG.md" not in files
        )
    return errors
