# Architecture

This document describes the shape of the backend: the packages, the layers
inside them, the interfaces between them, and the extension points that let a
REST API, a frontend and AI agents be added later without rework. The
requirements it satisfies are in [requirements.md](requirements.md) (the IDs
are cited in brackets).

## 1. Principles

The design follows the **hexagonal architecture** (also called ports and
adapters). The core of the application (the business rules and the use cases)
knows nothing about HTTP, files, WeRoad's JSON shapes or flight providers. It
defines the interfaces it needs, called **ports**: "give me departures", "price
this flight", "write this report". Code at the edge, called **adapters**,
implements those ports with real technology. Two consequences follow, and they
are the reason for this choice:

- The core can be fully tested with in-memory fakes in milliseconds, which is
  what makes TDD practical (NFR-4.1).
- Replacing a data source (WeRoad changes its API, a flight provider breaks, SerpApi
  is added) changes one adapter and nothing else (FR-4.9, NFR-1.4).

"Driving" adapters call into the core: today the CLI, later a REST API or an AI
agent. "Driven" adapters are called by the core: the WeRoad client, the flight
provider, the CSV writer, the cache. Both kinds sit outside, and every
dependency points inward.

## 2. Packages

The repo is a `uv` workspace (`uv` is a Python package and project manager, and a
workspace is several packages developed together in one repo with one lock file).
Each package has its own `pyproject.toml`, version, changelog, README, `src/`
and `tests/`, so any of them can later move to its own repo by extracting a
folder (NFR-1.2, NFR-4.5).

| Package | Import name | Purpose | Status |
|---|---|---|---|
| `weroad-catalog` | `weroad_catalog` | Typed async client for WeRoad's catalogue API: requests, pagination, response models. It contains no business rules. | Now |
| `flight-search` | `flight_search` | Provider-neutral flight search: request/offer models, a `FlightProvider` protocol, and the providers chosen under Q12 (data-sources.md §2). | Now |
| `trip-evaluator` | `trip_evaluator` | The application: domain, use cases, adapters onto the two libraries, YAML config, CSV report, CLI. | Now |
| `trip-api` | `trip_api` | REST API (FastAPI) over the `TripEvaluator` facade, for the frontend. | Later |
| `trip-agents` | `trip_agents` | AI agent entry point, for example an MCP server exposing the use cases as tools. | Later |

```mermaid
graph TD
    subgraph now["Now"]
        TE[trip-evaluator]
        WC[weroad-catalog]
        FS[flight-search]
    end
    subgraph later["Later (no code yet)"]
        API[trip-api]
        AG[trip-agents]
        FE[frontend]
    end
    TE --> WC
    TE --> FS
    API --> TE
    AG --> TE
    FE -. HTTP/JSON .-> API
```

The arrows are the only allowed dependencies. `weroad-catalog` and
`flight-search` are leaves: they do not know each other, and they do not know
the evaluator. The future packages depend on the evaluator's **public facade
only**. `import-linter` (a tool that fails the build when a module imports
something a declared contract forbids) enforces these rules in CI.

`weroad-catalog` and `flight-search` are separate packages, not folders, for two
reasons. Each has its own reason to change (WeRoad's API, Google's format)
independently of our business rules. Each could also have another consumer: a
price-history tracker would reuse the catalogue client, and any trip tool would
reuse the flight search.

## 3. Layers inside `trip-evaluator`

```mermaid
graph TD
    EP["<b>entrypoints</b><br/>cli<br/>bootstrap"]
    AD["<b>adapters</b><br/>weroad · flights<br/>reporting · config<br/>cache · logging"]
    APP["<b>application</b><br/>use cases · ports<br/>facade<br/>result models"]
    DOM["<b>domain</b><br/>entities<br/>value objects<br/>criteria · flight policy"]
    EP --> AD
    EP --> APP
    AD --> APP
    AD --> DOM
    APP --> DOM
```

| Layer | Contains | May import |
|---|---|---|
| `domain` | `Trip`, `Departure`, `Traveller`, `Money`, `Percentage`, `Place`, `MoneyPot`, `MeetingInfo`, `AgeBracket`, `Coordinator`, `RunWarning`, `FlightLeg`; the selection criteria; the flight selection policy (which day) and the flight ranking (price + value of time) | The standard library only |
| `application` | The use cases (`SearchTrips`, `PriceFlights`, `EvaluateTrips`); the ports (`typing.Protocol`); the `TripEvaluator` facade with its job contract (start, progress events, result, cancel); result models | `domain` |
| `adapters` | `weroad/` (maps `weroad_catalog` models to the domain, extracts text), `flights/` (wraps `flight_search`), `reporting/` (CSV and later JSON writers), `config/` (YAML → validated settings), `cache/` | `application`, `domain`, the two libraries, third-party I/O libraries |
| `entrypoints` | `cli` (Typer) and `bootstrap.build_evaluator(settings)`, the composition root | Everything below |

The composition root (`bootstrap`) is the single place where concrete adapters
are chosen and connected to the ports. It is public, so the future REST API and
agent packages reuse exactly the same wiring (NFR-2.3).

`import-linter` contracts (NFR-1.3, NFR-3.4):
1. Layers: `entrypoints` > `adapters` > `application` > `domain`.
2. `domain` and `application` must not import `weroad_catalog`, `flight_search`,
   `httpx`, `pydantic`, `yaml`, or any LLM library (`anthropic`, `openai`,
   `pydantic_ai`, `langchain`...).
3. `weroad_catalog` and `flight_search` must not import `trip_evaluator`.

## 4. Ports

The ports are the interfaces the application defines and the adapters
implement. They are expressed in domain terms, never in WeRoad's or Google's.

```python
class TripCatalog(Protocol):
    def departures(self, hint: CatalogQueryHint) -> AsyncIterator[Departure]: ...
    async def trip(self, slug: TripSlug) -> Trip: ...

class FlightQuotes(Protocol):
    async def search(self, request: LegRequest) -> Sequence[FlightLeg]: ...

class ReportWriter(Protocol):
    def write(self, report: EvaluationReport, destination: Path) -> None: ...

class ProgressReporter(Protocol):
    def advance(self, stage: Stage, done: int, total: int | None) -> None: ...
```

Text extraction is a port of the WeRoad adapter, not of the application, because
it interprets WeRoad's prose:

```python
class MoneyPotExtractor(Protocol):
    def extract(self, html: str) -> MoneyPotExtraction: ...   # amount | None, approximate, raw

class MeetingInfoExtractor(Protocol):
    def extract(self, faq: Sequence[FaqItem]) -> MeetingExtraction: ...
```

The first implementations use regular expressions. This is also where an AI
fallback can plug in later (section 7).

## 5. Main flow

```mermaid
sequenceDiagram
    participant CLI as cli
    participant TE as TripEvaluator (facade)
    participant ST as SearchTrips
    participant CAT as TripCatalog (weroad adapter)
    participant PF as PriceFlights
    participant FQ as FlightQuotes (flights adapter)
    participant RW as ReportWriter (csv)
    CLI->>TE: evaluate(query)
    TE->>ST: run(criteria)
    ST->>CAT: departures(hint from criteria)
    CAT-->>ST: departures (pre-filtered by server)
    ST->>ST: departure criteria evaluate(departure), authoritative
    ST->>CAT: trip(slug), once per kept trip, cached
    CAT-->>ST: Trip (cassa comune, meeting, airports, place)
    ST->>ST: trip criteria evaluate(trip), such as place
    ST-->>TE: selected departures + warnings
    TE->>PF: run(selected, origins, N, policy)
    PF->>FQ: search(leg), de-duplicated, cached
    FQ-->>PF: options
    PF->>PF: policy and ranking pick the best valid leg, else next origin
    PF-->>TE: priced departures + warnings
    TE-->>CLI: EvaluationReport
    CLI->>RW: write(report, path)
```

1. The criteria come from the YAML configuration (validated by `config`).
2. `SearchTrips` asks the catalogue for departures, passing a `CatalogQueryHint`.
   The hint is the set of server-side pre-filters the criteria can express, for
   example `discounted=True`. The WeRoad adapter translates the hint into the
   `POST /tours` body. A hint field that the server is not known to support is
   simply not sent.
3. Every departure is checked by the departure criteria (FR-2.7). Only the trips
   of the departures they keep are fetched, once per trip slug (FR-3.5), and checked
   by the trip criteria, which need the trip details (the place). A criterion
   returns a `Verdict`: kept or not, plus the warnings of a kept subject.
4. `PriceFlights` builds the outbound and return legs for each origin in priority
   order and asks `FlightQuotes`. The domain `FlightSelectionPolicy` decides which
   days are valid (same day first, shifted day as fallback, assumed meeting time
   when unknown), and `FlightRanking` picks the best valid option by price plus
   value of time. It falls back to the next origin when there is none (FR-4.3,
   FR-4.4 – FR-4.6).
5. The facade returns an `EvaluationReport`, a format-independent model, and the
   entry point decides how to write it (FR-5.5).

**Asynchronous jobs (NFR-2.4).** The facade exposes an evaluation as a job:
`start(query) -> JobId`, an async stream of progress events (stage, done/total,
warnings so far), `result(job_id)` and `cancel(job_id)`. The CLI starts a job and
awaits it while printing progress. The future REST API maps the same calls onto
`POST /evaluations`, server-sent events and `GET`/`DELETE`, so the frontend never
blocks on a long request. Jobs live in memory behind a `JobStore` port, which a
persistent store can replace when the API needs to survive restarts.

## 6. Extension points

| To add | You write | You touch |
|---|---|---|
| A selection criterion | A `Criterion[Departure]` or `Criterion[Trip]` subclass in `domain/criteria/` with `evaluate(subject) -> Verdict` and optionally `hint()` | One `CriterionEntry` in `DEPARTURE_CRITERIA`, `TRIP_CRITERIA` or `ALWAYS_APPLIED_CRITERIA` (`domain/criteria/registry.py`): its config key, the class, and a converter per parameter |
| A trip source | An adapter implementing `TripCatalog` | `bootstrap` |
| A flight provider (SerpApi, Duffel) | A `FlightProvider` in `flight_search` | The provider registry, and its config key |
| An output format (JSON, Excel) | A `ReportWriter` | The writer registry |
| A REST API | The `trip-api` package calling `TripEvaluator` | Nothing in `trip-evaluator` |
| An AI agent | The `trip-agents` package | Nothing in `trip-evaluator` |

Criteria are combined with the **Specification pattern**: each criterion is a
small object with an `evaluate` method returning a `Verdict`, and
`AllOf(criteria)` is itself a criterion. A new rule is therefore a new class, and
the existing rules and the use cases do not change (FR-2.8). Selection uses a
registry keyed by the YAML section name, not an `if` chain. A criterion judges
either a departure or a trip: the WeRoad listing gives each departure's dates,
price, discount, status and age bracket, while the destination is only in the
trip details, so departure criteria run first and trip details are fetched only
for the departures they keep.

Each registry entry builds its criterion from the parsed YAML section: it
converts each raw value (`20` to `Decimal("20")`) and reports a problem as a
`SectionError` naming the key, to which the configuration layer adds the path
(FR-6.2). A `VocabularyTally` counts the WeRoad values the domain does not
know over every listed departure, before any rule, so the run summary names a
new status even when other rules reject the departures that carry it.

## 7. AI agents: not now, ready for later

No agent and no LLM library is part of the product (NFR-3.1). The architecture
leaves two places where AI can be added without touching the core:

1. **AI as a driving adapter (an agent that uses our system).** A future
   `trip-agents` package exposes the facade's use cases as tools, for example
   through an MCP server (Model Context Protocol, the standard way to offer tools
   to an LLM agent). The inputs and outputs of the use cases are already typed,
   serialisable models, so the tool schemas can be generated from them. The
   agent can only do what the use cases allow, and the business rules stay in
   the domain.
2. **AI as a driven adapter (our system uses an LLM for one task).** If regular
   expressions fail on some Cassa comune or meeting texts, an
   `LlmMoneyPotExtractor` can implement the existing `MoneyPotExtractor` port,
   used as a fallback chain (regex first, LLM only on failure) chosen by
   configuration.

The `import-linter` contract that forbids LLM libraries in `domain` and
`application` guarantees that neither path can leak AI into the core.

## 8. Errors and partial failure

| Situation | Behaviour |
|---|---|
| Invalid configuration | Rejected before any network call, with the path in the file of each error; exit code 2 (FR-6.2) |
| Transient HTTP error (timeout, 429, 5xx) | Retried with backoff, bounded (NFR-5.1) |
| Unexpected response shape | `weroad_catalog` raises `CatalogSchemaError` naming the field. That departure or trip is skipped with a warning; if every request fails, the run fails (NFR-5.4, NFR-5.5) |
| Cassa comune or meeting time not extractable | Field empty and warning on the row; the departure is kept (FR-3.4) |
| No flight from any origin | The row is kept with empty flight columns and a "no connection" warning |
| Flight provider failure | Same as above, with the provider error in the warning |

Errors are typed exceptions inside each package. They are converted into
`RunWarning` values at the use-case boundary, and these warnings travel with the
result instead of being logged and forgotten. The run summary lists them
(FR-5.4).

## 9. Cross-cutting decisions

- **Models.** The domain uses frozen `dataclass`es (immutable, standard library
  only). The library packages use `pydantic` v2 models to validate external JSON
  at the boundary. The config adapter uses `pydantic` to validate YAML.
- **Concurrency.** `asyncio` with `httpx.AsyncClient`. Rate limiting and caching
  are decorators around the ports (`RateLimited(TripCatalog)`,
  `Cached(FlightQuotes)`), so the core is unaware of them. If a provider's client turns
  out to be synchronous, it runs in a thread pool behind the async port (checked
  in plan step 6).
- **Cache (NFR-5.3).** Two levels, both implemented as decorators around a port
  (`Memoised(TripCatalog)`, `Cached(FlightQuotes)`), so neither the use cases nor
  the adapters know about them:
  - *In-run memoisation*: an in-memory map from request key to result (or to
    the in-flight `asyncio` task, so two concurrent callers share one request).
    It lives as long as the run. It is what makes "one fetch per trip" and "one
    query per route and date" true.
  - *Persistent cache*: a `CacheStore` interface with a SQLite implementation,
    one file at `.cache/cache.sqlite3` (git-ignored). Enabled per source in
    configuration (NFR-5.3).

**The cache database.** It is a cache, not a data store: deleting it loses
nothing but time. The project's data output stays the CSV/JSON report (decided
2026-11-29), so there is no database of trips. A single table is enough:

```sql
CREATE TABLE cache_entry (
    namespace   TEXT    NOT NULL,  -- 'weroad.tours', 'weroad.travel', 'flights.fast_flights', ...
    key         TEXT    NOT NULL,  -- SHA-256 of the normalised request
    request     TEXT    NOT NULL,  -- the normalised request as JSON, for debugging
    payload     BLOB    NOT NULL,  -- the response, serialised as JSON, zlib-compressed
    stored_at   INTEGER NOT NULL,  -- Unix seconds, UTC
    expires_at  INTEGER NOT NULL,
    PRIMARY KEY (namespace, key)
) WITHOUT ROWID;
CREATE INDEX cache_entry_expiry ON cache_entry (expires_at);
```

How it is built and kept healthy:
- **Standard library only:** Python's `sqlite3`, no ORM and no server. The store
  runs the blocking calls in a worker thread behind the async `CacheStore` port.
- **The schema is created by the code at first use**, inside a transaction, and
  its version is recorded in SQLite's `PRAGMA user_version`. A later schema
  change bumps that number and runs a small migration function. Because it is a
  cache, an unknown or newer version is handled by deleting and recreating the
  file, never by failing the run.
- **Keys are content hashes.** The request is normalised (fixed field order,
  upper-case IATA codes, ISO dates, defaults made explicit), serialised to
  canonical JSON and hashed. Equal questions always land on the same entry, and
  `namespace` keeps sources apart and lets one source be purged alone.
- **Expiry** is checked on read (an expired entry is a miss). Expired rows are
  deleted at start-up and by `cache clear`. Writes use `INSERT OR REPLACE`.
- **Concurrency:** WAL mode (write-ahead logging, which lets readers work while
  one writer writes), one connection per process, and a short busy timeout. Two
  runs at the same time therefore do not corrupt it.
- **Payloads are the validated responses of the libraries,** not domain objects,
  so a change in the domain model never invalidates the cache.
- **Logging (NFR-9).** Standard `logging`. The libraries and layers only create
  module loggers. `bootstrap` installs the handlers: a console handler and a
  JSON-lines file per run. A `contextvars`-based filter adds `run_id`, `stage`,
  `trip`, `departure` and `origin` to every record, and that context follows
  `asyncio` tasks automatically. A second filter masks secrets. The setup lives
  in `adapters/logging/`, so the domain never sees a handler. Logs explain a
  run; they never carry results. Results travel in the `EvaluationReport` and
  its warnings, and each warning is also logged at `WARNING` with the same text.
- **Money and time.** `Decimal` plus a currency code. Destination-local times
  (NFR-6).
