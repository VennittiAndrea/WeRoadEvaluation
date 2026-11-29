# Requirements

These requirements derive from [ADR.md](../../ADR.md) and from the data actually
available ([data-sources.md](data-sources.md)). Each one has an ID so that the
plan, the tests and the commits can refer to it. "Must" is mandatory for the
step that delivers it. "Should" may be deferred, but only by recording the
decision. Terms are defined in [legend.md](legend.md).

Decisions taken with the owner are dated. Questions still open are listed at
the end with their proposed defaults, which stay in force until answered.

## Functional requirements

### FR-1 Trip catalogue

- **FR-1.1** The system must retrieve the departures offered on weroad.it (Italian
  market, prices in EUR).
- **FR-1.2** Only departures that can still be booked are kept. A departure is
  bookable when its sales status is in a configurable include-list. The default
  is `PLANNED`, `CONFIRMED` and `ALMOST_FULL`; `WAITING_LIST` is excluded (the
  departure is full and you can only queue). A status not seen before is kept
  and flagged with a warning, so that a new WeRoad status is noticed rather than
  silently dropped. Every row shows the status. (Q7)
- **FR-1.3** The system should use the server-side filters only to reduce the
  number of requests. Correctness must never depend on them (see FR-2.7).

### FR-2 Selection criteria

- **FR-2.1 Discount (first to deliver).** Select departures whose discount
  percentage is **at least** a configured minimum (inclusive, decided
  2026-11-29). A departure with no discount never matches.
- **FR-2.2 Target price.** Select departures whose price (after discount) is at
  most a configured maximum.
- **FR-2.3 Target days.** Select by trip length, either *exactly* N days or
  *within* a range [min, max]. A configuration argument selects the mode.
- **FR-2.4 Target period.** Select departures whose **start and end dates both
  lie inside** a period [start date, end date] (decided 2026-11-29).
- **FR-2.5 Target place.** Select by *country* or by *continent*. A configuration
  argument selects which one, and several values are allowed (for example Peru or
  Bolivia).
- **FR-2.6 Combination.** Any subset of criteria can be combined, and a departure
  is selected when it satisfies all of them (logical AND).
- **FR-2.7 Authority.** Every criterion is evaluated by our own domain code on the
  retrieved data, whatever the server has already filtered.
- **FR-2.8 Extensibility.** A new criterion can be added without modifying the
  existing criteria or the use cases: one new class plus one registry entry.
- **FR-2.9 Age (always applied).** WeRoad assigns each departure an age bracket
  (`ageBadge`: `18-25`, `25-35`, `35-49`, or none). A departure is kept when the
  traveller's configured age lies inside its bracket, bounds included, or when it
  has no bracket (open to all ages). A bracket in an unknown format is kept and
  flagged with a warning.

### FR-3 Trip enrichment

For each selected departure:

- **FR-3.1** The *Cassa comune* amount in EUR, plus whether it is approximate
  ("circa") and the original text.
- **FR-3.2** The meeting (start) time on day 1 and the meeting place. The parser
  accepts at least `HH:MM`, `HH.MM` and `ore HH` ("entro le ore 16"). In the
  2026-11-29 sample, 356 of 357 trips stated a time (data-sources.md §1.2).
- **FR-3.3** The destination airports: arrival for the outbound flight,
  departure for the return flight.
- **FR-3.4** When a value cannot be extracted, the field is left empty and the
  departure is flagged with a warning. The departure is neither dropped nor
  allowed to abort the run.
- **FR-3.5** Trip details are fetched once per trip, not once per departure,
  because many departures share the same trip.
- **FR-3.6** The departure's coordinator, when WeRoad has assigned one: full name
  and public Instagram link. Coordinators are assigned close to the departure
  date, so distant departures have none, and the report says "not assigned yet".

### FR-4 Flight evaluation

- **FR-4.1** The user configures a **default origin** airport and an ordered list
  of **alternative origins** (IATA codes). The default has the highest priority.
- **FR-4.2** The user configures how many origins to report (N, default 1).
- **FR-4.3** Fallback: when an origin has no usable connection, the next origin in
  the list is tried, until N origins with results have been found or the list is
  exhausted.
- **FR-4.4** The outbound flight goes from the origin to the trip's arrival
  airport. **Same day is preferred**, because a shifted day means an extra night
  not included in the price (decided 2026-11-29):
  1. **Preferred:** on the start date, arriving at least
     `flights.arrival_buffer` before the meeting time. The buffer is a
     configuration parameter (default `2h`).
  2. **Fallback:** the day before, at any time. Used only when no valid
     same-day option exists on that origin.
- **FR-4.4.1 Unknown meeting time** (not stated, or not extractable). The start
  date is still valid (decided 2026-11-29): the meeting time is assumed to be
  `flights.assumed_meeting_time` (default `18:00`, the median and the value of
  68% of trips in the sample), and the buffer applies to it. The row carries a
  warning that the time is assumed, with two ways to confirm it:
  - a ready-to-send email to WeRoad (`hello@weroad.it`, the address WeRoad gives
    for itinerary questions): a `mailto:` link with subject and body pre-filled
    in Italian, naming the trip and the departure date;
  - the coordinator's name and Instagram link when one is assigned (FR-3.6), or
    "coordinator not assigned yet".
- **FR-4.5** The return flight goes from the trip's return airport back to the
  same origin. **Same day is preferred:**
  1. **Preferred:** on the end date, at any time (the trip FAQ states that
     travellers are free to leave at any time on the last day).
  2. **Fallback:** the day after. Used only when no valid end-date option
     exists.
- **FR-4.5.1** Every row shows the chosen travel day of each leg (`same day`,
  `day before`, `day after`). A shifted day is flagged as needing an extra night,
  and no cost is added for it (decided 2026-11-29).
- **FR-4.5.2** The fallback days can be disabled in the configuration
  (`flights.allow_shifted_days: false`). In that case, a leg with no same-day
  option is reported as "no connection".
- **FR-4.6 Choosing an option: price first, time matters** (decided 2026-11-29).
  Among the options that satisfy the constraints, the one with the lowest
  **score** is chosen:
  `score = price + flights.time_value_per_hour × total travel time`.
  Total travel time is from departure to arrival, stops included. The value of
  time is set by the user (default €10 per hour, decided 2026-11-29). With the
  default, a flight 3 hours shorter is worth up to €30 more. The ranking is a
  replaceable domain policy, so it can be refined without touching the use case.
  A planned refinement (plan, F8) is to weigh a time difference **relative to the
  flight's length**: 2 hours matter little on a 14-hour flight but a lot on a
  2-hour one. The chosen option is reported
  with its price, departure and arrival times, carrier, number of stops,
  duration and score.
- **FR-4.7** Each leg carries a link to a page where the flight can be searched
  or booked, when the provider supplies one.
- **FR-4.8** Flights are searched for 1 adult in economy class. Baggage and
  flexible tickets are **not** considered for now (decided 2026-11-29) and are
  recorded as future options (plan, F7).
- **FR-4.9** The flight provider can be replaced or added without changing the
  use cases (see NFR-1.4).

### FR-5 Report

- **FR-5.1** A CSV file with at least: trip page link, place, start and end date,
  age bracket, sales status, price, base price, discount %, Cassa comune, meeting
  time (and whether it is assumed), coordinator.
- **FR-5.2** With flights enabled, there is **one row per departure and reported
  origin** (decided 2026-11-29). The rows of the same departure:
  - repeat the trip columns, so each row can be read on its own;
  - share a `departure_ref` value (for example `D017`) and carry an `option`
    column (`1/2`, `2/2`), so it is clear they belong to the same trip and
    departure;
  - stay adjacent, whatever the sort order.

  Each row adds: the origin, the outbound and return options (FR-4.6) with the
  travel day of each leg (FR-4.5.1), and an **estimated total** (trip price +
  Cassa comune + outbound + return).
- **FR-5.3** Rows are sorted deterministically: departures by their best estimated
  total, then by start date; within a departure, by option. Two runs on the same
  data produce identical files.
- **FR-5.4** A run summary is printed: counts per stage (retrieved, selected,
  enriched, priced) and the list of warnings, including the WeRoad emails to
  send (FR-4.4.1).
- **FR-5.5** The report is built from a format-independent report model. CSV is
  one writer among possible others (JSON for the frontend).
- **FR-5.6 Notice to the user** (decided 2026-11-29). Every report (a header line
  in the CSV, a field in JSON) and every run summary states:
  - this is an unofficial tool, not affiliated with WeRoad;
  - prices, discounts, availability and flights are indicative, as read at the
    given time, and may have changed;
  - bookings must be made on weroad.it (the row's trip link) and with the
    airline or agency for flights, where the final conditions apply.

  Each row's trip link is labelled as the place to verify and book. (This notice
  limits misunderstandings about the data. It does not make automated access
  compatible with WeRoad's terms; see NFR-10.5.)

### FR-6 Configuration and invocation

- **FR-6.1** The configuration is a YAML file with three kinds of content:
  - **Traveller (required):** `age`, and the future `nationality` (FR-7).
  - **Origins (required):** the default origin airport, plus optional
    alternatives in priority order.
  - **Options (all optional):** selection criteria (discount, price, days,
    period, places, sales statuses), flight options (N, buffer, assumed meeting
    time, shifted days, value of time) and technical settings (output, logging,
    rate limits, cache). Each has a documented default.

  ```yaml
  traveller:
    age: 32
  origins:
    default: BLQ
    alternatives: [MXP, FCO]
  criteria:                      # all optional, combined with AND
    discount: { min_percent: 20 }
    price: { max_eur: 1500 }
    days: { between: [7, 12] }   # or { exactly: 8 }
    period: { start: 2027-03-01, end: 2027-05-31 }
    place: { continents: [Asia, "Sud America"] }   # or { countries: [PE, BO] }
  flights:                       # all optional
    max_origins: 1
    arrival_buffer: 2h
    assumed_meeting_time: "18:00"
    allow_shifted_days: true
    time_value_per_hour: 10
  output:
    path: reports/discount.csv
  ```
- **FR-6.1.1** The example configuration files are the user's manual. Every key
  carries a comment that says what it does, its allowed values with the meaning
  of each, and its default. For example, `criteria.sales_status.include` lists
  the four statuses, explains each one, and says that `WAITING_LIST` is excluded
  by default because a full departure cannot be booked.
- **FR-6.2** The configuration is validated in full before any network call.
  Every error is reported with its path in the file (for example
  `traveller.age: required` or `criteria.discount.min_percent: must be between
  0 and 100`).
- **FR-6.3** A command-line entry point runs a configuration:
  `weroad-eval run --config <file>`.
- **FR-6.4** Secrets (future provider API keys) come from environment variables,
  never from the YAML files in the repo.

### FR-7 Entry requirements (future, after 1.0)

- **FR-7.1** The traveller's nationality is configured (`traveller.nationality`,
  default Italian). For each selected trip, the report states whether a
  traveller of that nationality needs a visa or an entry permit for the
  destination country, with the source and the date the information was read.
- **FR-7.2** The information comes through a dedicated port
  (`EntryRequirements`), so the source can change. Candidate sources still to be
  assessed under NFR-10: WeRoad's own entry-requirements page (each trip's FAQ
  links to `https://weroad.it/entry-requirements?destination=<ISO3>`), and
  official government sources such as the Italian foreign ministry's Viaggiare
  Sicuri.
- **FR-7.3** Entry rules change and carry legal weight. The report presents them
  as information to confirm, with the source link, never as a guarantee.

## Non-functional requirements

### NFR-1 Architecture

- **NFR-1.1** Hexagonal architecture (ports and adapters). The domain and the use
  cases depend only on interfaces (ports) that they define themselves. HTTP,
  files, WeRoad, flight providers and the CLI are adapters at the edge.
- **NFR-1.2** A one-repo workspace of self-contained packages with a one-way
  dependency graph ([architecture.md](architecture.md)), enforced by
  `import-linter` in CI.
- **NFR-1.3** The layering inside the application package (domain ← application
  ← adapters ← entry points) is enforced by `import-linter`.
- **NFR-1.4** Extension points exist as interfaces plus a registry for:
  selection criteria, trip catalogue sources, flight providers, flight ranking
  policies, report writers and entry points.

### NFR-2 Ready for an asynchronous frontend (API)

- **NFR-2.1** Every use case is reachable through one public facade
  (`TripEvaluator`). Its inputs and outputs are plain, immutable,
  JSON-serialisable models. A future REST API calls the same facade as the CLI,
  with no logic duplicated.
- **NFR-2.2** The use cases are `async` and accept an optional progress reporter
  and a cancellation signal.
- **NFR-2.3** The wiring of adapters (composition root) is a public function,
  reused by every entry point.
- **NFR-2.4** The frontend will be **asynchronous** (decided 2026-11-29): an
  evaluation runs as a background **job**, and the page never waits on a long
  request. The facade is designed for that contract from the start: start an
  evaluation and get a job id, follow its progress (stage, done/total, warnings
  so far) as a stream of events, fetch the result when done, cancel it. The CLI
  uses the same facade synchronously by awaiting the job.

### NFR-3 Ready for AI agents, without any now

- **NFR-3.1** No AI agent, LLM call or LLM library is part of the product for now.
- **NFR-3.2** An agent can be added later as **another entry point**: a separate
  package exposing the facade's use cases as tools (for example as an MCP server),
  without changes to domain or application code.
- **NFR-3.3** An AI-based extractor can be added later **behind an existing
  port** (for example a fallback for the Cassa comune text), selected by
  configuration, without changes to the use cases.
- **NFR-3.4** The domain and application layers are forbidden (by
  `import-linter`) from importing any AI/LLM library.

### NFR-4 Code quality and process

- **NFR-4.1** TDD: tests are written before the code they test (red, green,
  refactor). Every requirement delivered has at least one test that names its
  ID.
- **NFR-4.2** Python 3.13, `uv` workspace, `ruff` (lint and format), `mypy
  --strict`, `pytest`, `hypothesis` for property tests and `import-linter`, all
  run by `pre-commit` and by CI.
- **NFR-4.3** Every step is tested at every applicable level (unit,
  property-based, contract, recorded-response, golden-file, acceptance,
  mutation). The thresholds for line and branch coverage and for mutation score
  are those of [engineering-process.md §5](engineering-process.md), enforced in
  CI.
- **NFR-4.4** The default test run makes no network access. Live tests are marked
  `live` and run on demand.
- **NFR-4.5** Each package has its own semantic version (starting at `0.1.0`), a
  `CHANGELOG.md` in Keep a Changelog format and a README describing its public
  API.
- **NFR-4.6** Public functions and classes have docstrings (PEP 257) and full
  type hints. Comments follow the project's comment rules (few, short, why only).
- **NFR-4.7** The environment is self-contained (one `.venv` for the workspace,
  locked dependencies, Python pinned), and the git workflow, CI gate and release
  process follow [engineering-process.md](engineering-process.md).

### NFR-5 Reliability and politeness

- **NFR-5.1** Every HTTP call has a timeout, bounded retries with exponential
  backoff on transient errors (timeouts, 429, 5xx) and no retry on other 4xx
  errors.
- **NFR-5.2** Requests are rate-limited (configurable concurrency and minimum
  interval). The defaults are conservative: at most 4 concurrent requests and at
  most 4 per second per host.
- **NFR-5.3** Caching has two levels (architecture.md §9):
  - **In-run memoisation, always on.** Within one run, the same trip detail or
    the same flight query is fetched once, then reused from memory.
  - **Persistent cache across runs.** Flight quotes: time to live 6 h. WeRoad:
    departures 6 h, trip details 12 h. Caching WeRoad keeps the load we put on
    their servers as low as possible (NFR-10.5).
- **NFR-5.3.1** A cached value is never used beyond its time to live. Each price
  in the report shows when it was read. `--refresh` bypasses the cache for a run,
  and `cache clear` empties it.
- **NFR-5.4** A failing external source degrades the result and never crashes
  the run. Affected rows carry a warning, and the run ends with a non-zero exit
  code only on configuration errors or a total failure.
- **NFR-5.5** Responses from external sources are validated at the boundary.
  Unknown fields are ignored and a missing required field is a reported error,
  never a silent default.

### NFR-6 Correctness of data

- **NFR-6.1** Money uses `Decimal` with an explicit currency. Floats are never
  used for money.
- **NFR-6.2** Dates are `date` values. Meeting and flight times are
  destination-local `time` or `datetime` values, compared in the same local frame.
- **NFR-6.3** Every value in the report can be traced to its source (WeRoad
  field, provider, "assumed" or "computed").

### NFR-7 Performance

- **NFR-7.1** A discount scan of the full catalogue completes in under 10 minutes
  with a cold cache and under 1 minute with a warm cache, at the default rate
  limits, flights excluded.
- **NFR-7.2** Flight searches are de-duplicated: an identical query (route, date,
  parameters) is performed once per run, whatever the number of departures that
  need it. A fallback day is queried only when the preferred day yields no valid
  option.

### NFR-8 Security and privacy

- **NFR-8.1** No secrets in the repo. `.env` is git-ignored and keys are read
  from the environment.
- **NFR-8.2** No personal data of the user is sent to external services. The HTTP
  user agent is the project's documented one (NFR-10.3).
- **NFR-8.3** Dependencies are pinned through `uv.lock`, which is committed.
- **NFR-8.4** Coordinator data (name, Instagram link) is public data published by
  WeRoad. It appears only in the report, for the purpose of contacting the
  coordinator. It is not logged above `DEBUG`, never stored outside the cache and
  the reports, and never put in recorded test fixtures (fixtures use invented
  names).

### NFR-9 Logging and observability

Logging is a first-class feature (decided 2026-11-29), set up in step 0 and used
from the first line of product code. It answers "what did the run do, and why
did this row end up like this?" without re-running anything.

- **NFR-9.1 One logging setup.** Standard library `logging`, configured once by
  the entry point, through `bootstrap`. Library packages only create
  module-level loggers (`logging.getLogger(__name__)`) and never configure
  handlers. This is the Python convention, so that an embedding application (the
  future API) keeps control of its logging.
- **NFR-9.2 Two outputs.** A human-readable console log (level `INFO` by default)
  and a JSON-lines log file per run (level `DEBUG` by default) under
  `logs/<run-id>.jsonl`. Both levels and the file path are configurable in YAML
  and overridable from the CLI (`--log-level`, `-v`).
- **NFR-9.3 Run correlation.** Each run gets a `run_id`. Each record carries it,
  together with the context it concerns (`stage`, `trip`, `departure`,
  `origin`), through `contextvars`, so the context follows `asyncio` tasks
  without being passed by hand. The run id is also written in the report.
- **NFR-9.4 What is logged.**
  - `INFO`: start and end of each stage, with counts and duration; the effective
    configuration, with secrets masked.
  - `DEBUG`: every external request (method, URL, status, duration, attempt,
    cache hit or miss) and every criterion decision (departure, criterion,
    matched or rejected, and why).
  - `WARNING`: every degraded result: an extraction failure, an assumed meeting
    time, a missing connection or a provider error. Each warning carries the same
    text as the report's warning column.
  - `ERROR`: a failed stage or a total failure, with the exception chained.
- **NFR-9.5 No secrets or personal data in logs.** API keys and tokens are
  masked by a logging filter, which is tested.
- **NFR-9.6 Log retention.** Run log files older than a configurable age
  (default 30 days) are deleted at start-up.
- **NFR-9.7 Testable.** Tests assert on log records (`caplog`) for the
  `WARNING` and `INFO` stage events, so that logging cannot silently regress.

### NFR-10 Terms of use of the sources

- **NFR-10.1** Every external source (WeRoad, each flight provider, any future
  source) has a written assessment of its terms of use and robots.txt in
  [data-sources.md](data-sources.md). It quotes the relevant clause, gives the
  date it was checked and concludes "allowed", "allowed with conditions" or
  "not allowed".
- **NFR-10.2** A source assessed "not allowed" is used only under an explicit,
  dated decision of the owner recorded in data-sources.md, with the reason and
  the date by which it is to be revisited.
- **NFR-10.3** The client identifies itself honestly: a documented user agent of
  the form `WeRoadEvaluation/<version> (+<project URL>)`, never a disguised
  browser. An exception needs a decision recorded as in NFR-10.2. **Recorded
  exception (owner, 2026-11-29):** fast-flights, the primary flight provider,
  presents itself to Google as a Chrome browser (data-sources.md §2).
- **NFR-10.4** Terms are re-checked before each release (step 8) and whenever a
  source starts refusing requests.
- **NFR-10.5** WeRoad is used under the owner's decision of 2026-11-29. The owner
  has written to WeRoad asking for permission, and an answer is expected. Until
  then the terms are set aside, and the question is revisited when the answer
  arrives and in any case before the tool is shared or published. While they are set aside, the tool keeps the load on
  WeRoad minimal: the rate limits of NFR-5.2, the persistent cache of NFR-5.3,
  server-side pre-filters where trusted, the honest user agent, and the user
  notice of FR-5.6.

## Open questions

| # | Question | Status |
|---|---|---|
| Q1 | Discount threshold inclusive or strict? | **Answered 2026-11-29:** inclusive (FR-2.1) |
| Q2 | Period filter: whole trip or start date only? | **Answered 2026-11-29:** start and end inside the period (FR-2.4) |
| Q3 | Outbound: day 1 only, or also the day before? | **Answered 2026-11-29:** same day preferred, day before as fallback (FR-4.4) |
| Q4 | Return: last day only, or also the day after? | **Answered 2026-11-29:** same day preferred, day after as fallback (FR-4.5) |
| Q5 | CSV layout with N origins | **Answered 2026-11-29:** one row per departure and origin, grouped (FR-5.2) |
| Q6 | Which flight per leg? | **Answered 2026-11-29:** price plus duration (FR-4.6). The default value of time (€10/h) is a proposal |
| Q7 | Which sales statuses count as bookable? | **Answered 2026-11-29:** all but `WAITING_LIST` by default; the user sets the list in the config, documented with comments (FR-1.2, FR-6.1.1) |
| Q8 | Flight parameters | **Answered 2026-11-29:** 1 adult, economy; baggage and flexible tickets later (FR-4.8) |
| Q9 | AI agents | **Answered:** none for now (ADR "Agentic AI", NFR-3) |
| Q10 | Extra night for a shifted day | **Answered 2026-11-29:** flag only (FR-4.5.1) |
| Q11 | How to obtain WeRoad data given its terms | **Answered 2026-11-29:** the owner has asked WeRoad for permission and expects it; terms set aside meanwhile; user notice added (NFR-10.5, FR-5.6) |
| Q12 | Which flight data source | **Answered 2026-11-29:** fast-flights as primary, SerpApi (free tier) as secondary; NFR-10.3 exception recorded (data-sources.md §2.2) |
| Q13 | Value of time for the flight score (FR-4.6) | **Answered 2026-11-29:** set by the user, default €10/h; scaling by flight length kept for later (F8) |
