import pytest

from devtools.mutation import MutationReport, parse_mutmut_results

RESULTS = """\
    pkg.mod.x_f__mutmut_1: killed
    pkg.mod.x_f__mutmut_2: killed
    pkg.mod.x_f__mutmut_3: survived
    pkg.mod.x_g__mutmut_1: no tests
    pkg.mod.x_g__mutmut_2: timeout
"""


def test_results_are_counted_by_status() -> None:
    report = parse_mutmut_results(RESULTS)
    assert report.total == 5
    assert report.killed == 2
    assert report.not_killed == [
        "pkg.mod.x_f__mutmut_3: survived",
        "pkg.mod.x_g__mutmut_1: no tests",
        "pkg.mod.x_g__mutmut_2: timeout",
    ]


def test_the_score_is_the_share_of_killed_mutants() -> None:
    assert parse_mutmut_results(RESULTS).score == pytest.approx(40.0)


def test_skipped_mutants_do_not_count() -> None:
    report = parse_mutmut_results("    a: killed\n    b: skipped\n")
    assert (report.total, report.score) == (1, 100.0)


def test_no_mutants_scores_a_full_pass() -> None:
    report = parse_mutmut_results("")
    assert report == MutationReport(total=0, killed=0, not_killed=[])
    assert report.score == 100.0


def test_lines_that_are_not_results_are_ignored() -> None:
    report = parse_mutmut_results("Some banner\n    a: killed\n\n")
    assert report.total == 1
