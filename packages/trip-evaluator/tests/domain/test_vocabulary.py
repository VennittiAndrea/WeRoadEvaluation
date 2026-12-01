from collections.abc import Callable

from trip_evaluator.domain.diagnostics import RunWarning, Stage
from trip_evaluator.domain.entities import Departure
from trip_evaluator.domain.values import AgeBracket, SalesStatus, Unrecognized
from trip_evaluator.domain.vocabulary import (
    AGE_BRACKET,
    SALES_STATUS,
    UnrecognizedValue,
    VocabularyTally,
    unrecognized_values,
)

type DepartureFactory = Callable[..., Departure]


class TestUnrecognizedValues:
    def test_a_departure_in_known_terms_has_none(self, make_departure: DepartureFactory) -> None:
        departure = make_departure(sales_status=SalesStatus.PLANNED, age_bracket=AgeBracket(18, 25))

        assert unrecognized_values(departure) == ()

    def test_lists_each_unrecognized_field(self, make_departure: DepartureFactory) -> None:
        departure = make_departure(
            sales_status=Unrecognized("SOLD_OUT"), age_bracket=Unrecognized("over-60")
        )

        assert unrecognized_values(departure) == (
            UnrecognizedValue(SALES_STATUS, "SOLD_OUT"),
            UnrecognizedValue(AGE_BRACKET, "over-60"),
        )

    def test_field_names_read_as_in_the_report(self) -> None:
        assert (SALES_STATUS, AGE_BRACKET) == ("sales status", "age bracket")


class TestVocabularyTally:
    def test_an_empty_run_warns_of_nothing(self) -> None:
        assert VocabularyTally().warnings() == ()

    def test_fr_1_2_counts_new_values_over_the_whole_run(
        self, make_departure: DepartureFactory
    ) -> None:
        tally = VocabularyTally()
        for departure in (
            make_departure(sales_status=Unrecognized("SOLD_OUT")),
            make_departure(sales_status=SalesStatus.PLANNED),
            make_departure(sales_status=Unrecognized("SOLD_OUT"), age_bracket=Unrecognized("60+")),
        ):
            tally.record(departure)

        assert tally.warnings() == (
            RunWarning(
                Stage.SELECTION,
                "catalogue",
                "WeRoad sent age bracket '60+' on 1 departure, which this version does not know",
            ),
            RunWarning(
                Stage.SELECTION,
                "catalogue",
                "WeRoad sent sales status 'SOLD_OUT' on 2 departures, "
                "which this version does not know",
            ),
        )

    def test_warnings_are_sorted_by_field_then_value(
        self, make_departure: DepartureFactory
    ) -> None:
        tally = VocabularyTally()
        for raw in ("ZZ", "AA"):
            tally.record(make_departure(sales_status=Unrecognized(raw)))

        assert [warning.message.split("'")[1] for warning in tally.warnings()] == ["AA", "ZZ"]
