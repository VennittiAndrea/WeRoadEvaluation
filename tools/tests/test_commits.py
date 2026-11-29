import subprocess
from pathlib import Path

import pytest

from devtools.commits import check_commit_title, missing_changelog_entries


@pytest.mark.parametrize(
    "title",
    [
        "feat: add the discount criterion",
        "fix(weroad-catalog): retry on 503",
        "feat(domain)!: rename departure fields",
        "release(trip-evaluator): v0.2.0",
        "chore: bump ruff to 0.18",
    ],
)
def test_conventional_titles_are_accepted(title: str) -> None:
    assert check_commit_title(title) is None


@pytest.mark.parametrize(
    ("title", "reason"),
    [
        ("add the discount criterion", "must start with '<type>[(scope)][!]: '"),
        ("feature: add x", "must start with '<type>[(scope)][!]: '"),
        ("feat(Domain): add x", "must start with '<type>[(scope)][!]: '"),
        ("feat:add x", "must start with '<type>[(scope)][!]: '"),
        ("feat: Add x", "summary must start with a lower-case letter or a digit"),
        ("feat: add x.", "must not end with a period"),
        ("feat: " + "x" * 67, "is 73 characters long; the limit is 72"),
        ("", "is empty"),
    ],
)
def test_malformed_titles_are_rejected_with_a_reason(title: str, reason: str) -> None:
    error = check_commit_title(title)
    assert error is not None
    assert reason in error


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(repo: Path, title: str, files: dict[str, str]) -> None:
    for relative, content in files.items():
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", title)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.name", "Test")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    _git(tmp_path, "config", "commit.gpgsign", "false")
    _commit(tmp_path, "chore: start", {"README.md": "x\n"})
    return tmp_path


def test_a_feat_commit_with_its_changelog_line_passes(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(
        repo,
        "feat(pkg-a): add thing",
        {"packages/pkg-a/src/a/thing.py": "x = 1\n", "packages/pkg-a/CHANGELOG.md": "- thing\n"},
    )
    assert missing_changelog_entries(repo, base, "HEAD") == []


def test_a_feat_commit_without_its_changelog_line_is_reported(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "feat(pkg-a): add thing", {"packages/pkg-a/src/a/thing.py": "x = 1\n"})
    sha = _git(repo, "rev-parse", "--short", "HEAD")
    assert missing_changelog_entries(repo, base, "HEAD") == [
        f"{sha} feat(pkg-a): add thing: changes packages/pkg-a/src but not "
        "packages/pkg-a/CHANGELOG.md"
    ]


def test_the_changelog_line_must_be_in_the_same_commit(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "fix(pkg-a): repair", {"packages/pkg-a/src/a/thing.py": "x = 2\n"})
    _commit(repo, "docs(pkg-a): changelog", {"packages/pkg-a/CHANGELOG.md": "- repair\n"})
    assert len(missing_changelog_entries(repo, base, "HEAD")) == 1


def test_commits_that_add_no_behaviour_need_no_changelog_line(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "refactor(pkg-a): rename", {"packages/pkg-a/src/a/thing.py": "y = 1\n"})
    _commit(repo, "test(pkg-a): cover", {"packages/pkg-a/tests/test_thing.py": "\n"})
    assert missing_changelog_entries(repo, base, "HEAD") == []


def test_each_package_needs_its_own_changelog_line(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(
        repo,
        "feat: add to both",
        {
            "packages/pkg-a/src/a/x.py": "1\n",
            "packages/pkg-b/src/b/y.py": "2\n",
            "packages/pkg-a/CHANGELOG.md": "- x\n",
        },
    )
    errors = missing_changelog_entries(repo, base, "HEAD")
    assert len(errors) == 1
    assert "packages/pkg-b/CHANGELOG.md" in errors[0]
