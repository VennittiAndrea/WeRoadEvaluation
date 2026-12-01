# trip-evaluator

The application: selects WeRoad departures by the user's criteria, enriches them
(Cassa comune, meeting time, airports), prices the flights and writes the report.

It is organised in four layers, each allowed to import only the layers below it
(checked by `import-linter`):

| Layer | Contains |
|---|---|
| `entrypoints` | Command-line interface and the composition root |
| `adapters` | Implementations of the ports (WeRoad, flights, reports, config, cache, logging) |
| `application` | Use cases, ports and the `TripEvaluator` facade |
| `domain` | Business vocabulary and rules; standard library only |

## Domain

The business vocabulary and rules, in `trip_evaluator.domain`, standard library
only:

| Module | Contents |
|---|---|
| `money`, `percentage` | `Money` (exact `Decimal` amount and ISO 4217 currency; no arithmetic or comparison across currencies) and `Percentage` (0-100) |
| `values` | `DateRange`, `Place`, `AirportCode`, `TripSlug`, `MoneyPot`, `MeetingInfo` and `TimeSource`, `AgeBracket`, `SalesStatus`, `Coordinator`, and `Unrecognized` for a source value outside the known vocabulary |
| `entities` | `Trip`, `Departure`, `Traveller` |
| `diagnostics` | `RunWarning` and the `Stage` that raised it |
| `vocabulary` | `VocabularyTally`, which counts the WeRoad values this version does not know over a run |
| `criteria.framework` | `Criterion[S]` (judges a departure or a trip and returns a `Verdict`), `AllOf`, `CatalogQueryHint` |
| `criteria.discount` | `MinDiscount(min_percent)` |
| `criteria.always_applied` | `AgeFits(traveller)`, `BookableStatus(include)` |
| `criteria.sections` | `CriterionEntry` (builds a criterion from its YAML section), `Parameter`, the converters and `SectionError` |
| `criteria.registry` | `DEPARTURE_CRITERIA`, `TRIP_CRITERIA` and `ALWAYS_APPLIED_CRITERIA`, keyed by the section name under `criteria:` in the configuration |

Every value object and entity validates every field on construction and raises
`TypeError` or `ValueError` with a message naming the field. `Coordinator`'s
`repr` hides the name and link (NFR-8.4).

**Public API:** not yet defined (plan step 4). Everything importable from the
package root is public; modules whose name starts with `_` are internal.
