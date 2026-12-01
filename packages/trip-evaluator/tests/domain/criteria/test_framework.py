from dataclasses import dataclass, field
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from trip_evaluator.domain.criteria.always_applied import AgeFits, BookableStatus
from trip_evaluator.domain.criteria.discount import MinDiscount
from trip_evaluator.domain.criteria.framework import (
    ACCEPTED,
    NO_HINT,
    REJECTED,
    AllOf,
    CatalogQueryHint,
    Criterion,
    Verdict,
)
from trip_evaluator.domain.diagnostics import RunWarning, Stage
from trip_evaluator.domain.entities import Traveller


@dataclass(frozen=True)
class Fixed(Criterion[int]):
    """A criterion that returns the same verdict and hint whatever the subject."""

    verdict: Verdict
    fixed_hint: CatalogQueryHint = field(default=NO_HINT)
    calls: list[int] = field(default_factory=list, compare=False)

    def evaluate(self, subject: int) -> Verdict:
        self.calls.append(subject)
        return self.verdict

    def hint(self) -> CatalogQueryHint:
        return self.fixed_hint


@dataclass(frozen=True)
class AtLeast(Criterion[int]):
    minimum: int

    def evaluate(self, subject: int) -> Verdict:
        return ACCEPTED if subject >= self.minimum else REJECTED


def warning(subject: str) -> RunWarning:
    return RunWarning(Stage.SELECTION, subject, "flagged")


hints = st.builds(CatalogQueryHint, discounted_only=st.booleans())
warnings = st.builds(
    RunWarning,
    stage=st.sampled_from(Stage),
    subject=st.sampled_from(["tour-1", "tour-2"]),
    message=st.sampled_from(["unknown status", "unknown age bracket"]),
)
verdicts = st.one_of(
    st.just(REJECTED),
    st.lists(warnings, max_size=2).map(lambda found: Verdict(matched=True, warnings=tuple(found))),
)
fixed_criteria = st.builds(Fixed, verdict=verdicts, fixed_hint=hints)
subjects = st.integers(min_value=-60, max_value=60)
# Mixes fixed verdicts with verdicts that depend on the subject.
criteria = st.one_of(fixed_criteria, st.builds(AtLeast, st.integers(min_value=-50, max_value=50)))


class TestRunWarning:
    def test_keeps_stage_subject_and_message(self) -> None:
        found = RunWarning(Stage.SELECTION, "tour-1", "unknown status SOLD_OUT")

        assert (found.stage, found.subject, found.message) == (
            Stage.SELECTION,
            "tour-1",
            "unknown status SOLD_OUT",
        )

    @pytest.mark.parametrize(
        ("subject", "message", "error"),
        [(" ", "text", "warning subject"), ("tour-1", "", "warning message")],
    )
    def test_rejects_blank_text(self, subject: str, message: str, error: str) -> None:
        with pytest.raises(ValueError, match=f"^{error} must not be blank$"):
            RunWarning(Stage.SELECTION, subject, message)

    def test_rejects_a_stage_that_is_not_one(self) -> None:
        with pytest.raises(TypeError, match=r"^warning stage must be Stage, not str$"):
            RunWarning("selection", "tour-1", "text")  # type: ignore[arg-type]

    def test_stages_follow_the_pipeline(self) -> None:
        assert [stage.value for stage in Stage] == ["selection", "enrichment", "flights"]


class TestVerdict:
    def test_accepted_and_rejected_carry_no_warnings(self) -> None:
        assert Verdict(matched=True) == ACCEPTED
        assert Verdict(matched=False) == REJECTED
        assert ACCEPTED.warnings == REJECTED.warnings == ()

    def test_an_acceptance_can_carry_warnings(self) -> None:
        verdict = Verdict(matched=True, warnings=(warning("tour-1"),))

        assert verdict.warnings == (warning("tour-1"),)

    def test_a_rejection_cannot_carry_warnings(self) -> None:
        with pytest.raises(ValueError, match=r"^a rejection carries no warnings$"):
            Verdict(matched=False, warnings=(warning("tour-1"),))


class TestCatalogQueryHint:
    def test_no_hint_asks_for_everything(self) -> None:
        assert CatalogQueryHint(discounted_only=False) == NO_HINT

    @pytest.mark.parametrize(
        ("left", "right", "combined"),
        [(False, False, False), (True, False, True), (False, True, True), (True, True, True)],
    )
    def test_combining_keeps_every_restriction(
        self, left: bool, right: bool, combined: bool
    ) -> None:
        assert CatalogQueryHint(left).combine(CatalogQueryHint(right)) == CatalogQueryHint(combined)


@given(hints, hints)
def test_combining_hints_is_commutative(a: CatalogQueryHint, b: CatalogQueryHint) -> None:
    assert a.combine(b) == b.combine(a)


@given(hints, hints, hints)
def test_combining_hints_is_associative(
    a: CatalogQueryHint, b: CatalogQueryHint, c: CatalogQueryHint
) -> None:
    assert a.combine(b).combine(c) == a.combine(b.combine(c))


@given(hints)
def test_no_hint_is_neutral(a: CatalogQueryHint) -> None:
    assert a.combine(NO_HINT) == a == NO_HINT.combine(a)


class TestCriterion:
    def test_a_criterion_without_a_hint_asks_for_everything(self) -> None:
        assert AtLeast(3).hint() == NO_HINT

    @pytest.mark.parametrize(
        "criterion",
        [
            AllOf[int](()),
            MinDiscount(Decimal(10)),
            AgeFits(Traveller(30)),
            BookableStatus(),
        ],
    )
    def test_slotted_criteria_have_no_instance_dict(self, criterion: object) -> None:
        assert not hasattr(criterion, "__dict__")


class TestAllOf:
    def test_fr_2_6_matches_when_every_criterion_matches(self) -> None:
        assert AllOf((AtLeast(3), AtLeast(5))).evaluate(5) == ACCEPTED

    def test_fr_2_6_rejects_when_one_criterion_rejects(self) -> None:
        assert AllOf((AtLeast(3), AtLeast(5))).evaluate(4) == REJECTED

    def test_gathers_warnings_in_criteria_order(self) -> None:
        first = Fixed(Verdict(matched=True, warnings=(warning("tour-1"),)))
        second = Fixed(Verdict(matched=True, warnings=(warning("tour-2"),)))

        verdict = AllOf((first, second)).evaluate(0)

        assert verdict == Verdict(matched=True, warnings=(warning("tour-1"), warning("tour-2")))

    def test_drops_warnings_when_rejecting(self) -> None:
        warns = Fixed(Verdict(matched=True, warnings=(warning("tour-1"),)))

        assert AllOf((warns, Fixed(REJECTED))).evaluate(0) == REJECTED

    def test_stops_at_the_first_rejection(self) -> None:
        after = Fixed(ACCEPTED)

        AllOf((Fixed(REJECTED), after)).evaluate(0)

        assert after.calls == []

    def test_hint_combines_every_criterion_hint(self) -> None:
        discounted = Fixed(ACCEPTED, fixed_hint=CatalogQueryHint(discounted_only=True))

        assert AllOf((Fixed(ACCEPTED), discounted)).hint() == CatalogQueryHint(discounted_only=True)

    def test_an_empty_hint_asks_for_everything(self) -> None:
        assert AllOf[int](()).hint() == NO_HINT


@given(st.integers())
def test_fr_2_6_all_of_nothing_matches_everything(subject: int) -> None:
    assert AllOf[int](()).evaluate(subject) == ACCEPTED


@given(criteria, subjects)
def test_all_of_one_criterion_behaves_like_it(criterion: Criterion[int], subject: int) -> None:
    combined = AllOf((criterion,))

    assert combined.evaluate(subject) == criterion.evaluate(subject)
    assert combined.hint() == criterion.hint()


@given(
    st.lists(criteria, max_size=5).flatmap(
        lambda found: st.tuples(st.just(found), st.permutations(found))
    ),
    subjects,
)
def test_all_of_is_order_independent(
    orders: tuple[list[Criterion[int]], list[Criterion[int]]], subject: int
) -> None:
    original, shuffled = (AllOf(tuple(order)) for order in orders)
    first, second = original.evaluate(subject), shuffled.evaluate(subject)

    assert first.matched == second.matched
    assert sorted(map(repr, first.warnings)) == sorted(map(repr, second.warnings))
    assert original.hint() == shuffled.hint()


@given(st.lists(criteria, max_size=4), st.lists(criteria, max_size=4), subjects)
def test_nesting_all_of_changes_nothing(
    left: list[Criterion[int]], right: list[Criterion[int]], subject: int
) -> None:
    flat = AllOf((*left, *right))
    nested = AllOf((AllOf(tuple(left)), AllOf(tuple(right))))

    assert nested.evaluate(subject) == flat.evaluate(subject)
    assert nested.hint() == flat.hint()
