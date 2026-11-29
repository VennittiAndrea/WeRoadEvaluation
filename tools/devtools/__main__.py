"""Command line for the repository checks: ``python -m devtools <command>``."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from devtools.changelog import check_changelog
from devtools.commits import check_commit_title, commit_titles, missing_changelog_entries
from devtools.release import ReleaseError, find_packages, verify_release


def _report(errors: Sequence[str]) -> int:
    for error in errors:
        print(error, file=sys.stderr)  # noqa: T201 - this is the tool's output channel
    return 1 if errors else 0


def _check_changelogs(args: argparse.Namespace) -> int:
    errors: list[str] = []
    for package in find_packages(args.root):
        if not package.changelog.is_file():
            errors.append(f"{package.name}: CHANGELOG.md is missing")
            continue
        text = package.changelog.read_text(encoding="utf-8")
        errors.extend(
            f"{package.name}: {problem}"
            for problem in check_changelog(text, manifest_version=package.version)
        )
    return _report(errors)


def _check_commit_msg(args: argparse.Namespace) -> int:
    lines = Path(args.message_file).read_text(encoding="utf-8").splitlines()
    title = next((line for line in lines if not line.startswith("#")), "")
    error = check_commit_title(title, allow_fixup=args.allow_fixup)
    return _report([] if error is None else [f"{title!r}: {error}"])


def _check_commits(args: argparse.Namespace) -> int:
    errors = [
        f"{sha} {title}: {problem}"
        for sha, title in commit_titles(args.repo, args.base, args.head)
        if (problem := check_commit_title(title)) is not None
    ]
    errors.extend(missing_changelog_entries(args.repo, args.base, args.head))
    return _report(errors)


def _release_notes(args: argparse.Namespace) -> int:
    try:
        notes = verify_release(args.root, args.tag)
    except ReleaseError as error:
        return _report([str(error)])
    print(notes)  # noqa: T201 - the notes are the command's output
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="devtools", description=__doc__)
    commands = parser.add_subparsers(required=True)

    changelogs = commands.add_parser("check-changelogs", help="validate every package changelog")
    changelogs.add_argument("--root", type=Path, default=Path())
    changelogs.set_defaults(handler=_check_changelogs)

    message = commands.add_parser("check-commit-msg", help="validate a commit message file")
    message.add_argument("message_file")
    message.add_argument("--allow-fixup", action="store_true", help="accept fixup!/squash!")
    message.set_defaults(handler=_check_commit_msg)

    commits = commands.add_parser("check-commits", help="validate the commits in BASE..HEAD")
    commits.add_argument("--repo", type=Path, default=Path())
    commits.add_argument("base")
    commits.add_argument("head")
    commits.set_defaults(handler=_check_commits)

    notes = commands.add_parser("release-notes", help="verify a release tag and print its notes")
    notes.add_argument("--root", type=Path, default=Path())
    notes.add_argument("tag")
    notes.set_defaults(handler=_release_notes)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    args = _parser().parse_args(argv)
    exit_code: int = args.handler(args)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
