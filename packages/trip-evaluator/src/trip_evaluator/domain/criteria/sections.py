"""Building a criterion from its configuration section (FR-2.8, FR-6.2).

A registry entry declares a criterion's parameters and how each raw YAML value
becomes a domain value, so adding a criterion needs no conversion code in the
configuration layer. Errors name the key; the configuration layer adds the path
in front (`criteria.discount.` + `min_percent: required`).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType

from trip_evaluator.domain._checks import is_percentage
from trip_evaluator.domain.criteria.framework import Criterion
from trip_evaluator.domain.values import SalesStatus


class SectionError(ValueError):
    """A configuration section that cannot build its criterion."""

    def __init__(self, key: str | None, reason: str) -> None:
        """Record the offending key, or `None` when the section as a whole is wrong."""
        super().__init__(reason if key is None else f"{key}: {reason}")
        self.key = key
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Parameter:
    """One key of a criterion's section.

    Attributes:
        convert: Turns the raw YAML value into the domain value, raising
            `TypeError` or `ValueError` with a reason that does not repeat the key.
        required: Whether the key must be present; an absent optional key leaves
            the criterion's default.
    """

    convert: Callable[[object], object]
    required: bool = True


@dataclass(frozen=True, slots=True)
class CriterionEntry[S]:
    """How a configuration section builds one kind of criterion.

    Attributes:
        build: The criterion class, called with the converted parameters.
        parameters: The section's keys, each with its converter.
    """

    build: Callable[..., Criterion[S]]
    parameters: Mapping[str, Parameter]

    def __post_init__(self) -> None:
        """Freeze a copy of the parameter table, so the registry cannot change later."""
        object.__setattr__(self, "parameters", MappingProxyType(dict(self.parameters)))

    def from_section(self, section: object) -> Criterion[S]:
        """Build the criterion from a parsed YAML section.

        Raises:
            SectionError: The section is not a mapping, has an unknown or missing
                key, a value that cannot be converted, or values the criterion
                rejects together.
        """
        if not isinstance(section, Mapping):
            reason = f"must be a mapping of keys, not {type(section).__name__}"
            raise SectionError(None, reason)
        unknown = sorted(str(key) for key in section if key not in self.parameters)
        if unknown:
            reason = f"unknown key, expected one of {', '.join(sorted(self.parameters))}"
            raise SectionError(unknown[0], reason)
        arguments: dict[str, object] = {}
        for key, parameter in self.parameters.items():
            if key not in section:
                if parameter.required:
                    raise SectionError(key, "required")
                continue
            try:
                arguments[key] = parameter.convert(section[key])
            except (TypeError, ValueError) as error:
                raise SectionError(key, str(error)) from error
        try:
            return self.build(**arguments)
        except (TypeError, ValueError) as error:
            raise SectionError(None, str(error)) from error


def number(raw: object) -> Decimal:
    """Convert a YAML number to an exact `Decimal` (`12.5` gives `Decimal("12.5")`)."""
    if isinstance(raw, bool) or not isinstance(raw, int | float | Decimal):
        msg = f"must be a number, not {type(raw).__name__}"
        raise TypeError(msg)
    # repr() of a float is its shortest round-trip text, so 0.1 stays 0.1.
    return Decimal(repr(raw)) if isinstance(raw, float) else Decimal(raw)


def percentage(raw: object) -> Decimal:
    """Convert a YAML number from 0 to 100 inclusive."""
    value = number(raw)
    if not is_percentage(value):
        msg = f"must be between 0 and 100, got {value}"
        raise ValueError(msg)
    return value


def sales_statuses(raw: object) -> frozenset[SalesStatus]:
    """Convert a YAML list of status names, spelled as WeRoad does (`CONFIRMED`)."""
    if not isinstance(raw, list):
        msg = f"must be a list of sales statuses, not {type(raw).__name__}"
        raise TypeError(msg)
    if not raw:
        msg = "must name at least one sales status"
        raise ValueError(msg)
    known = {status.value: status for status in SalesStatus}
    statuses: set[SalesStatus] = set()
    for name in raw:
        status = known.get(name) if isinstance(name, str) else None
        if status is None:
            msg = f"unknown sales status {name!r}, expected one of {', '.join(known)}"
            raise ValueError(msg)
        statuses.add(status)
    return frozenset(statuses)
