import io
import subprocess
from pathlib import Path

import pytest

from devtools.__main__ import main

GOOD_CHANGELOG = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0] - 2026-12-01\n\n- First.\n"


def _package(root: Path, name: str, version: str, changelog: str) -> None:
    directory = root / "packages" / name
    directory.mkdir(parents=True)
    (directory / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n'
    )
    (directory / "CHANGELOG.md").write_text(changelog)


def test_check_changelogs_passes_on_consistent_packages(tmp_path: Path) -> None:
    _package(tmp_path, "pkg-a", "0.1.0", GOOD_CHANGELOG)
    assert main(["check-changelogs", "--root", str(tmp_path)]) == 0


def test_check_changelogs_reports_each_problem_with_its_package(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _package(tmp_path, "pkg-a", "0.0.1", GOOD_CHANGELOG)
    _package(tmp_path, "pkg-b", "0.1.0", "# Changelog\n")
    assert main(["check-changelogs", "--root", str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert "pkg-a: manifest version 0.0.1 is older than the latest release 0.1.0" in err
    assert "pkg-b: the first section must be '## [Unreleased]'" in err


def test_check_changelogs_reports_a_missing_changelog(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _package(tmp_path, "pkg-a", "0.1.0", GOOD_CHANGELOG)
    (tmp_path / "packages" / "pkg-a" / "CHANGELOG.md").unlink()
    assert main(["check-changelogs", "--root", str(tmp_path)]) == 1
    assert "pkg-a: CHANGELOG.md is missing" in capsys.readouterr().err


def test_check_commit_msg_reads_the_first_non_comment_line(tmp_path: Path) -> None:
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text("# Please enter the commit message\nfeat: add x\n\nBody.\n")
    assert main(["check-commit-msg", str(message)]) == 0


def test_check_commit_msg_rejects_a_bad_title(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text("Added stuff.\n")
    assert main(["check-commit-msg", str(message)]) == 1
    assert "must start with '<type>[(scope)][!]: '" in capsys.readouterr().err


def test_check_commit_msg_allows_fixups_only_when_asked(tmp_path: Path) -> None:
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text("fixup! feat: add x\n")
    assert main(["check-commit-msg", str(message)]) == 1
    assert main(["check-commit-msg", "--allow-fixup", str(message)]) == 0


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def test_check_commits_reports_titles_and_missing_changelog_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.name", "Test")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "README.md").write_text("x\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "chore: start")
    base = _git(tmp_path, "rev-parse", "HEAD")
    source = tmp_path / "packages" / "pkg-a" / "src" / "a.py"
    source.parent.mkdir(parents=True)
    source.write_text("x = 1\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "feat: Add x")

    assert main(["check-commits", "--repo", str(tmp_path), base, "HEAD"]) == 1
    err = capsys.readouterr().err
    assert "feat: Add x: summary must start with a lower-case letter or a digit" in err
    assert "changes packages/pkg-a/src but not packages/pkg-a/CHANGELOG.md" in err


def test_release_notes_prints_the_section_for_a_valid_tag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _package(tmp_path, "pkg-a", "0.1.0", GOOD_CHANGELOG)
    assert main(["release-notes", "--root", str(tmp_path), "pkg-a-v0.1.0"]) == 0
    assert capsys.readouterr().out == "- First.\n"


def test_release_notes_fails_for_an_inconsistent_tag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _package(tmp_path, "pkg-a", "0.1.0", GOOD_CHANGELOG)
    assert main(["release-notes", "--root", str(tmp_path), "pkg-a-v0.2.0"]) == 1
    assert "tag version 0.2.0 differs from the manifest 0.1.0" in capsys.readouterr().err


def test_mutation_gate_passes_at_or_above_the_threshold(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("    a: killed\n    b: killed\n    c: survived\n"))
    assert main(["mutation-gate", "--threshold", "66"]) == 0
    assert "2/3 mutants killed (66.7%)" in capsys.readouterr().out


def test_mutation_gate_fails_below_the_threshold_and_lists_the_gaps(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("    a: killed\n    c: survived\n"))
    assert main(["mutation-gate", "--threshold", "90"]) == 1
    captured = capsys.readouterr()
    assert "1/2 mutants killed (50.0%)" in captured.out
    assert "c: survived" in captured.err


def test_mutation_gate_passes_when_there_is_nothing_to_mutate(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main(["mutation-gate", "--threshold", "90"]) == 0
    assert "no mutants" in capsys.readouterr().out
