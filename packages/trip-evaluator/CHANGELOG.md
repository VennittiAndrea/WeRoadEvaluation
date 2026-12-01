# Changelog

All notable changes to `trip-evaluator` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the package uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Package skeleton with its version read from the manifest.
- Logging foundation: a readable console log and one JSON-lines file per run,
  with run and stage context that follows asyncio tasks, secret masking and
  30-day retention of old run logs.
- Domain `Money` (exact `Decimal` amount with an ISO 4217 currency, no
  arithmetic or comparison across currencies) and `Percentage` (0-100), both
  printed in plain notation (`1000 EUR`, never `1E+3 EUR`).
- Domain value objects for trips and departures: `DateRange`, `Place`,
  `AirportCode`, `TripSlug` (consecutive hyphens included, as WeRoad writes them), `MoneyPot`, `MeetingInfo` with its `TimeSource`,
  `AgeBracket`, `SalesStatus`, `Coordinator` (whose `repr` hides the name and
  link), and `Unrecognized` for source
  values outside the known vocabulary.
- Domain entities `Trip`, `Departure` and `Traveller`. Every field of the domain
  types is checked on construction, with an error naming the field.
- Selection criteria framework: `Criterion` over a departure or a trip, its
  `Verdict` with the `RunWarning`s of a kept subject, the `AllOf` combinator
  and the `CatalogQueryHint` that narrows the catalogue download.
- `MinDiscount` criterion (FR-2.1): keeps departures discounted by at least
  `min_percent`, inclusive; registered under the configuration key `discount`.
- Criteria registries keyed by their section under `criteria:`. Each entry
  declares its parameters and converts the raw YAML values (`discount`,
  `sales_status`); errors name the key, as in `min_percent: required`.
- Rules applied to every selection: `AgeFits` (FR-2.9), the traveller's age
  within the departure's bracket, bounds included, and `BookableStatus`
  (FR-1.2), every sales status except `WAITING_LIST` by default, its
  include-list a frozenset of `SalesStatus`. An age
  bracket or status not recognised keeps the departure with a warning.
- `VocabularyTally`: counts the sales statuses and age brackets WeRoad sends that
  this version does not know, over every listed departure, so the run summary
  names them even when other rules reject those departures.
