# Implementation plan

The backend is built in nine steps (0-8). Each step produces something that
works and is tested, and each one builds on the previous one. Steps 0-4 deliver
the first usable tool, the discount search to CSV (milestone **M1**). Steps 5-7
complete the ADR scope with all criteria and flight prices (milestone **M2**).
Step 8 hardens it into a release. The steps after that are recorded so the
architecture keeps room for them, but they are not scheduled.

Requirement IDs refer to [requirements.md](requirements.md) and design terms to
[architecture.md](architecture.md).

```mermaid
graph LR
    S0[0 Workspace] --> S1[1 Domain + discount]
    S0 --> S2[2 weroad-catalog]
    S1 --> S3[3 WeRoad adapter]
    S2 --> S3
    S3 --> S4[4 Vertical slice CSV]
    S4 --> M1((M1))
    M1 --> S5[5 All criteria]
    S0 --> S6[6 flight-search]
    S5 --> S7[7 Flight evaluation]
    S6 --> S7
    S7 --> M2((M2))
    M2 --> S8[8 Hardening + v1.0]
```

Steps 1 and 2 are independent, and so is step 6, so they can be developed in
parallel.

> **WeRoad's terms (2026-11-29).** WeRoad's terms forbid automated collection
> ([data-sources.md §1.4](data-sources.md)). The owner has decided to set them
> aside for now and has asked WeRoad for permission (requirements NFR-10.5), so
> no step is blocked. Step 6 uses fast-flights, with SerpApi as fallback (Q12).

## Definition of done common to every step

A step is done only when all of the following hold, in addition to its own list:

The process behind these points (environment, git, CI, releases, testing) is
defined in [engineering-process.md](engineering-process.md).

1. **TDD.** Tests were written before the code: each behaviour is added red →
   green → refactor. Each requirement delivered has a test whose name or
   docstring cites its ID.
2. **Tested at every applicable level.** Unit, property-based, contract,
   recorded-response, golden-file, acceptance and mutation tests, as listed in
   engineering-process.md §5. Every bug found during the step has a test that
   reproduces it.
3. **Thresholds met.** Coverage and mutation score as in engineering-process.md
   §5. No flaky test: the suite passes 10 times in a row
   (`pytest --count 10` on the step's new tests).
4. **No network in tests.** The default `pytest` run passes offline. Live tests
   carry the `live` marker.
5. **Atomic commits.** One logical change per commit, Conventional Commits
   titles, and every commit passes the checks on its own
   (engineering-process.md §2.2).
6. **Merged through the gate.** The work is on a `feat/` or `fix/` branch,
   reached `main` through a pull request with all required checks green
   (engineering-process.md §3.3), and was merged by rebase.
7. **Changelog and API docs.** Every user-visible change has its line under
   `## [Unreleased]` in its package's `CHANGELOG.md`, in the same commit. Each
   package README documents its new public API.
8. **Docs updated.** These documents reflect what was actually built. Any
   deviation from the plan is recorded here with its reason, and every open
   question answered during the step is updated in requirements.md.
9. **Reviewed.** The diff has been reviewed (`/review-changes`) and the findings
   fixed or explicitly accepted.

---

## Step 0: Toolchain and workspace

**Goal.** An empty but complete workspace in which every quality gate, the git
workflow and the release pipeline already run, so that the first line of product
code is born under the rules (engineering-process.md).

**Scope.**
- Install `uv`. Create the **self-contained environment**: `.python-version`
  (3.13), one `.venv/` for the whole workspace, all dev tools as locked
  `[dependency-groups]`, and a decision recorded on keeping the interpreter
  inside the repo (`UV_PYTHON_INSTALL_DIR`) (engineering-process.md §1).
- Root `pyproject.toml` with the workspace definition and the shared `ruff`,
  `mypy`, `pytest` and `coverage` settings. `uv.lock` committed (NFR-8.3).
- Git hooks via `pre-commit`: `commit-msg` (Conventional Commits),
  `pre-commit` and `pre-push` stages (engineering-process.md §3.1).
- GitHub Actions: the branch-push workflow (§3.2), the pull-request gate (§3.3,
  including the per-commit check, coverage, mutation, changelog, `pip-audit`,
  `gitleaks`, lock freshness), the `main` workflow (§3.4) and the tag-triggered
  release workflow (§4.3).
- Branch protection on `main`, documented in the README. Setting it is a manual
  step in the GitHub repo settings, which you do.
- A pull-request template with the definition-of-done checklist.
- Three packages (`weroad-catalog`, `flight-search`, `trip-evaluator`) with
  `src/` layout, version `0.1.0`, `CHANGELOG.md`, `README.md` and a placeholder
  test each.
- `trip-evaluator`'s internal layers (`domain`, `application`, `adapters`,
  `entrypoints`) as empty packages.
- `import-linter` contracts from architecture.md §3, including the
  LLM-library ban (NFR-3.4).
- `.gitignore` (including `.venv/`, `.env`, the cache and log directories),
  `.editorconfig`.
- Root `README.md`: what the project is and how to set it up.
- **Logging foundation** in `trip_evaluator.adapters.logging`: console and
  JSON-lines handlers, the `contextvars` context filter (`run_id`, `stage`...),
  the secret-masking filter, retention clean-up and a `configure_logging(settings)`
  function. It exists before any product code, so every later step logs from its
  first line.

**Requirements.** NFR-1.2, NFR-1.3, NFR-3.4, NFR-4.2, NFR-4.4, NFR-4.5,
NFR-8.1, NFR-8.3, NFR-9.1 – NFR-9.3, NFR-9.5 – NFR-9.7.

**Definition of done.** Status on 2026-12-04: step 0 is on `main` (pull
request #1, rebase and merge, 2026-12-01). The three unticked items still need
to be exercised on the GitHub repository.
- [x] `uv sync --locked` from a fresh clone creates `.venv` with Python 3.13.18
      and installs everything; `uv run pytest` passes (96 tests); nothing is
      installed outside the repo except `uv` and the interpreter in uv's folder
      (engineering-process.md §1).
- [x] A malformed commit title is rejected by the `commit-msg` hook and a file with
      a lint error by the `pre-commit` hook (both run through `pre-commit`; the
      hooks themselves are installed by the user, engineering-process.md §1).
- [ ] A test PR containing one deliberately failing intermediate commit is
      blocked by the per-commit check, even though its final commit is green.
- [ ] A PR changing a package's `src/` in a `feat` commit without a changelog
      line is blocked. (The rule itself is tested locally against real git
      repositories in `tools/tests/test_commits.py`.)
- [ ] The release workflow, run on a test tag, builds the wheel and sdist and
      creates a GitHub Release with the changelog section as notes. The test
      release is then deleted.
- [x] `mutmut` runs on Python 3.13: on the retention module it generated 7
      mutants; the one survivor revealed a missing boundary test, now added. How
      it must be run is recorded in engineering-process.md §5.
- [x] `uv run --package <pkg> pytest packages/<pkg>` passes for each package on
      its own.
- [x] Adding `import trip_evaluator` inside `weroad_catalog` makes
      `lint-imports` fail, and so does adding `import httpx` inside
      `trip_evaluator.domain`. Both were tried, then reverted.
- [x] CI runs on push and is green (pull request #1, 2026-11-30). The first runs
      found two faults, both fixed: `astral-sh/setup-uv` publishes no `v10` tag, so
      it is pinned to `v10.4.0`, and the mutation job must install the whole
      workspace from the repository root, or mutmut is missing. The per-commit
      replay passed on every commit.
- [x] The changelog check fails when a manifest version is older than the
      latest release or a section heading is malformed, and the release check
      fails when the tagged version has no changelog section. (Rule refined in
      step 0: during development the manifest holds the *upcoming* version, which
      has no section until the release commit adds it.)
- [x] Logging tests: a record emitted inside a context carries `run_id` and
      `stage`, including from inside an `asyncio` task; the file handler writes one
      valid JSON object per line; a value registered as secret never appears in
      either output; files older than the retention age are deleted, and a file
      exactly at the limit is kept.
- [x] Every workflow passes `actionlint` (with `shellcheck` on `run:` blocks).

---

## Step 1: Domain model and the discount criterion

**Goal.** The pure business core: the vocabulary of the problem, and the
criteria framework with its first rule.

**Scope.**
- Value objects: `Money` (`Decimal` + currency), `DateRange`, `Place` (country
  name and ISO code, continent), `TripSlug`, `MoneyPot`, `MeetingInfo` (time,
  place, and whether the time is stated or assumed), `AgeBracket`,
  `SalesStatus`, `Coordinator` (name, Instagram link).
- Entities: `Trip` (slug, title, days, place, money pot, meeting info, airports,
  link), `Departure` (id, trip slug, dates, price, base price, discount %,
  promotion label, sales status, age bracket, coordinator) and `Traveller` (age).
- The `Criterion[S]` base, judging a departure or a trip, with
  `evaluate(subject) -> Verdict` and `hint() -> CatalogQueryHint`, the `AllOf`
  combinator, and a registry keyed by config name.
- `MinDiscount(min_percent)`, inclusive (FR-2.1).
- The always-applied rules: `AgeFits(traveller)` (FR-2.9) and
  `BookableStatus(include)` (FR-1.2).
- `RunWarning` value type (stage, subject, message).

**Out of scope.** All I/O, the other optional criteria (step 5).

**Requirements.** FR-1.2, FR-2.1, FR-2.6 – FR-2.9, NFR-6.1, NFR-6.2.

**Definition of done.**
- [x] The domain imports only the standard library (contract green). Beyond the
      import contract, which lists forbidden libraries,
      `tests/domain/test_domain_imports.py` checks every domain import against
      `sys.stdlib_module_names`; an injected `import yaml` made it fail.
- [x] `MinDiscount` tests cover: no discount, below, equal, above, 0% and 100%
      thresholds, and an invalid threshold (rejected at construction).
- [x] `AgeFits` tests cover: inside, both bounds (age 25 fits `18-25` and
      `25-35`), outside, no bracket (fits), and an unknown format (fits, with a
      warning). `BookableStatus` tests cover each known status and an unknown
      one (kept, with a warning).
- [x] Property tests (`hypothesis`): `AllOf([])` matches everything; `AllOf` is
      order-independent; `AllOf([c])` behaves like `c`. Also: nesting `AllOf`
      changes nothing, hints combine commutatively and associatively, each
      rule matches exactly the inputs its definition says, and no registered
      criterion keeps a departure its own hint would hide (FR-2.7; a
      deliberately unsound hint made it fail).
- [x] `Money` refuses arithmetic across currencies, and no `float` reaches it.
- [x] Domain coverage ≥ 95%: 100% of lines and branches. Mutation score 99.9%
      (733 of 734 killed). The survivor turns the format code `"f"` into `"F"`,
      which differ only for NaN and infinity, values `Money` and `Percentage`
      reject: an equivalent mutant. The domain tests pass 10 runs in a row.
- [x] Reviewed (2026-12-01). The review found no high-severity defect. Its
      findings were fixed in their own commits: criteria built from their
      configuration section with converted values; `sales_status` in an
      always-applied registry; unknown WeRoad values tallied over the whole
      run; every field type-checked; coordinator data kept out of `repr`;
      numbers printed in plain notation; whole error messages in tests; wider
      property tests. Checking the 357 stored trips against the value objects
      found one real slug with two hyphens in a row, now accepted.

**Deviations from the plan (2026-11-30).**
- *Criteria judge a departure or a trip, not both.* The plan had
  `matches(departure, trip)`, but the catalogue listing does not carry the
  destination: only the trip details do. With one signature, every trip would
  have to be fetched before any filtering. `Criterion[S]` is generic instead:
  departure criteria run on the listing, and only the trips of the departures
  they keep are fetched and judged by the trip criteria (so far only place, step
  5). The registry holds the two kinds in `DEPARTURE_CRITERIA` and
  `TRIP_CRITERIA`.
- *`evaluate` returns a `Verdict`, not a bool,* so that a rule can keep a
  departure *and* flag it (an unknown age bracket or status), as FR-1.2 and
  FR-2.9 require. A rejection carries no warnings.
- *`RunWarning`, not `Warning`:* `Warning` is a Python built-in.
- *Value objects added:* `Percentage` (a departure's discount), `AirportCode`
  (the trip's airports) and `Unrecognized` (a WeRoad value outside the known
  vocabulary, which the rules keep with a warning).
- *Registry entries build their criterion from the YAML section.* A
  `CriterionEntry` (`domain/criteria/sections.py`) pairs the criterion class
  with its parameters, each with a converter from the raw YAML value (`20` to
  `Decimal("20")`, `["CONFIRMED"]` to a set of `SalesStatus`). Errors name the
  key in FR-6.2's form (`min_percent: required`); the configuration layer adds
  the path in front. A third registry, `ALWAYS_APPLIED_CRITERIA`, holds
  `sales_status`, built from `{}` when the section is absent.
- *`VocabularyTally` added:* a rejected departure carries no warning, so a new
  WeRoad status seen only on departures another rule rejects would go
  unnoticed. The tally counts unknown values over every listed departure, for
  the run summary.

---

## Step 2: The `weroad-catalog` client

**Goal.** A faithful, typed and polite client for WeRoad's catalogue API, with no
business rules in it.

**Scope.**
- `WeRoadCatalogClient` (async, `httpx`) with
  `search_tours(filters, page) / iter_tours(filters)`,
  `get_travel(slug)` and `iter_travel_tours(slug)`.
- `pydantic` response models for the fields listed in data-sources.md §1. Unknown
  fields are ignored; a missing required field raises `CatalogSchemaError`.
- Pagination, timeouts, bounded retries with backoff, a rate limiter, the
  documented user agent (NFR-10.3).
- Recorded fixtures: real responses saved once from the live API and trimmed to
  a few records, with coordinator names and links replaced by invented ones
  (NFR-8.4).
- **Spike:** establish the working formats of the `POST /tours` filters
  (`dateFrom`/`dateTo`, `priceFrom`/`priceTo`, `durationFrom`/`durationTo`,
  `destinationId`, how continents are expressed, page size) and complete the
  lists of `salesStatus` and `ageBadge` values over a full scan. Update the trust
  table in data-sources.md §1.1.

**Requirements.** FR-1.1, FR-1.3, NFR-5.1, NFR-5.2, NFR-5.5, NFR-8.2.

**Definition of done.**
- [ ] Each endpoint is tested against recorded fixtures with a mocked transport
      (`respx`).
- [ ] Retry tests: a 503 followed by a 200 succeeds; a 404 is not retried; a
      persistent timeout fails after the configured number of attempts.
- [ ] The rate limiter is tested with a fake clock (no real sleeping in tests).
- [ ] A schema-drift test: a fixture with a required field removed raises
      `CatalogSchemaError` naming the field.
- [ ] A `live` smoke test fetches one page of tours and one travel and validates
      them. It was run once and passed.
- [ ] The data-sources.md filter table is updated with the spike results.

---

## Step 3: The WeRoad adapter (catalogue, enrichment and text extraction)

**Goal.** Turn WeRoad data into domain objects, including the two free-text
fields.

**Scope.**
- `WeRoadTripCatalog` implementing `TripCatalog`: it translates a
  `CatalogQueryHint` into the request body (only the fields verified in step 2),
  maps tour and travel models to `Departure` and `Trip`, and caches trips per
  slug within a run.
- `RegexMoneyPotExtractor`: "circa <strong>210 euro</strong>", "210€", "€ 210",
  ranges ("150-200 euro" → upper bound, flagged), an absent amount → `None`.
- `RegexMeetingInfoExtractor`: it finds the meeting FAQ item by its question and
  parses "ci incontriamo alle HH:MM", `HH.MM` and "ore HH" ("entro le ore 16");
  it also extracts free-departure text for the last day when present. The
  2026-11-29 sample (356/357 stated, data-sources.md §1.2) is the baseline.
- Coordinator mapping from the departure record (FR-3.6).
- Extraction failures become `RunWarning`s (FR-3.4).
- A **corpus test**: fetch the detail of every trip once (live, on demand), run
  both extractors, and report the success rate and the failing texts. The
  failing texts are added as fixtures and fixed by TDD.

**Requirements.** FR-1.2, FR-3.1 – FR-3.6, NFR-6.3, NFR-8.4.

**Definition of done.**
- [ ] The mapping tests use the step 2 fixtures and produce exactly the expected
      domain objects.
- [ ] The extractor tests cover every textual variant found in the corpus run.
- [ ] Corpus run: the Cassa comune amount is extracted for ≥ 95% of the trips
      that state one, and the meeting time for ≥ 95% of the trips whose meeting
      FAQ contains a time. The success rates and the residual failures are
      recorded in data-sources.md.
- [ ] One trip fetch per slug per run is verified by a test that counts calls.

---

## Step 4: Vertical slice, discount search to CSV (milestone M1)

**Goal.** The first end-to-end tool: `weroad-eval run --config discount.yaml`
writes a CSV of discounted trips with Cassa comune and meeting time.

**Scope.**
- Config adapter: a YAML schema (`pydantic`) with the required `traveller.age`
  and `origins.default`, the optional `origins.alternatives`,
  `criteria.discount`, `criteria.sales_status`, `output.path`, `http.*` and
  `cache.*` (FR-6.1). Whole-file validation with path-based error messages;
  `config/examples/discount.yaml`.
- The user notice (FR-5.6) in the CSV header and in the run summary.
- The `SearchTrips` use case and the `TripEvaluator` facade (`async`, with an
  optional `ProgressReporter`); the `EvaluationReport` model with rows and
  warnings.
- `CsvReportWriter` with the FR-5.1 columns, deterministic order (FR-5.3) and
  UTF-8 encoding (Excel-friendly with a BOM, decided and documented).
- `bootstrap.build_evaluator(settings)` and the Typer CLI: `run`, and
  `validate-config`. Run summary printed at the end (FR-5.4).
- Exit codes: 0 OK (even with warnings), 2 invalid configuration, 1 total failure.

**Requirements.** FR-2.1, FR-2.9, FR-5.1, FR-5.3 – FR-5.6, FR-6.1 – FR-6.3,
NFR-2.1 – NFR-2.3, NFR-5.4, NFR-9.2, NFR-9.4 (the `--log-level`/`-v` options and the
per-stage `INFO` events).

**Definition of done.**
- [ ] An acceptance test runs the facade with an in-memory `TripCatalog` fake and
      checks the exact CSV produced (golden file).
- [ ] An invalid-config test checks that every error is reported with its path
      and that no network call happens.
- [ ] A live run with `min_percent: 20` produced a CSV. Five rows were checked by
      hand against the website: price, discount, dates, Cassa comune and meeting
      time all match.
- [ ] The facade's result model serialises to JSON (`json.dumps` via its
      `to_dict()`, or a `pydantic.TypeAdapter` in a test), which proves it is
      ready for an API.
- [ ] `trip-evaluator` is released as `0.1.0` and `weroad-catalog` as `0.1.0` in
      their changelogs and tagged.

---

## Step 5: The remaining criteria and server-side hints

**Goal.** All ADR selection modes, combinable.

**Scope.**
- `MaxPrice(amount)`; `Days.exactly(n)` / `Days.between(min, max)`;
  `Period(start, end)` with start and end dates both inside (FR-2.4);
  `PlaceIn(countries=[...] | continents=[...])`, matching on ISO code for
  countries and on normalised names for continents.
- Each criterion's `hint()`, emitted only for the server filters verified in
  step 2. The adapter maps continent and country names to WeRoad IDs, through
  `/search/destinations` if needed (spike inside the step).
- Config schema and examples for each criterion, plus one combined example.

**Requirements.** FR-2.2 – FR-2.8.

**Definition of done.**
- [ ] Each criterion has boundary tests (equal, just inside, just outside) and
      invalid-parameter tests.
- [ ] A property test: for random departures and random criteria, the result
      with server hints applied (simulated by a fake catalogue that honours the
      hints) equals the result without hints. Hints never change the result, only
      the cost.
- [ ] A combined live run (discount + price + days + period + continent) was
      checked by hand on 5 rows.
- [ ] Adding a dummy criterion in a test needs only the class and one registry
      line, with no other code changes (FR-2.8 demonstrated).

---

## Step 6: The `flight-search` package

**Goal.** Reliable access to flight prices behind a provider-neutral interface.

**Scope.**
- **Spike first:** record the terms assessments of the free candidates of Q12,
  fast-flights (Google) and SerpApi (NFR-10.1). Then, for a sample of real
  routes and dates (for example BLQ → PDL, MXP → KEF, FCO → LIM), measure what
  each one returns: coverage, **exact departure and arrival times**, duration,
  carrier, stops, price, age of the price, booking link. Measure also whether
  its client is sync or async, its failure modes and a safe request rate.
  Confirm the primary and secondary provider from these results and record the
  decision here.
- Models: `FlightSearchRequest` (origin, destination, date, passengers, cabin)
  and `FlightOffer` (legs, departure and arrival local times, carrier, stops,
  duration, price, booking/search URL).
- The `FlightProvider` protocol, the primary and secondary providers chosen by
  the spike (each run in a thread if its client is synchronous), a provider
  registry, a fallback chain (secondary used when the primary fails), rate
  limiting and retries.

**Requirements.** FR-4.6 – FR-4.9, NFR-5.1, NFR-5.2.

**Definition of done.**
- [ ] The spike's findings are recorded in data-sources.md §2.
- [ ] Parsing tests run against recorded provider output.
- [ ] A **contract test suite** (one set of tests every provider must pass) runs
      against a fake provider and, marked `live`, against the real provider.
- [ ] A provider failure surfaces as a typed error, never as an empty result that
      would look like "no flights".
- [ ] `flight-search` is released as `0.1.0`.

---

## Step 7: Flight evaluation (milestone M2)

**Goal.** The report gains outbound and return flights from the preferred
origins, and an estimated total cost.

**Scope.**
- Domain `FlightSelectionPolicy`, in preference order: outbound on the start
  date, arriving at least `arrival_buffer` before the meeting time; else the day
  before. Return on the end date; else the day after. Shifted days can be
  disabled. When the meeting time is unknown, `assumed_meeting_time` replaces it
  and the start date stays valid (FR-4.4.1). The chosen day is reported and a
  shifted day is flagged (FR-4.4 – FR-4.5.2). The fallback day is searched only
  when the preferred day yields nothing valid.
- Domain `FlightRanking` (replaceable): among the valid options of a day, the
  lowest `price + time_value_per_hour × total travel time` wins (FR-4.6).
- Assumed-meeting-time warning (FR-4.4.1): a `mailto:hello@weroad.it` link with
  an Italian subject and body naming the trip and the departure date, plus the
  coordinator's name and Instagram link, or "not assigned yet".
- The `PriceFlights` use case: origins in priority order; N origins; fallback to
  the next origin when there is no valid connection; the outbound to
  `outboundArrivalCode` and the return from `inboundDepartureCode`.
- The `FlightQuotes` adapter over `flight_search`, with de-duplication of
  identical queries within a run (in-run memoisation) and the persistent flight
  cache, if the chosen provider's terms allow storing (NFR-5.3, NFR-7.2).
- Report: one row per departure and origin, grouped by `departure_ref` and
  `option` (FR-5.2); the flight columns with the score; the estimated total =
  price + Cassa comune + outbound + return. Rows without a connection keep their
  trip data.
- Config: `origins.default`, `origins.alternatives`, `flights.max_origins` (N),
  `flights.arrival_buffer`, `flights.assumed_meeting_time`,
  `flights.allow_shifted_days`, `flights.time_value_per_hour`,
  `flights.provider`.

**Requirements.** FR-4.1 – FR-4.8, FR-5.2, NFR-7.2.

**Definition of done.**
- [ ] Policy tests: a same-day arrival exactly at the buffer limit is accepted, a
      minute later is rejected; a valid same-day option wins even when a
      day-before one is cheaper; the day before is used only when no same-day
      option is valid; the same rules hold for the return and the day after;
      unknown meeting time → the assumed time is used, the start date stays
      valid, and the warning carries the `mailto:` link and the coordinator (or
      "not assigned yet"); `allow_shifted_days: false` → "no connection"; the
      chosen day and the extra-night flag appear in the row.
- [ ] Ranking tests: with €10/h, a flight €25 dearer but 3 h shorter wins, and
      one €35 dearer loses; equal scores are ordered deterministically.
      Property test: lowering an option's price or duration never worsens its
      rank.
- [ ] Layout test (golden file): with N=2, the two rows of a departure share
      `departure_ref`, carry `1/2` and `2/2`, and stay adjacent after sorting.
- [ ] A query-count test: when the preferred day has a valid option, the
      fallback day is never queried.
- [ ] Fallback tests: origin 1 has no valid flight → origin 2 is used; with N=2
      both are reported; all origins fail → empty flight columns and a warning.
- [ ] A de-duplication test: two departures needing the same route and date make
      one provider call.
- [ ] A live run with 2 origins was checked by hand on 3 rows against Google
      Flights (price within the expected drift, times match).
- [ ] The total is computed in `Decimal`, and a row missing any component shows
      the total as empty with the reason in a warning column, never a partial
      sum.

---

## Step 8: Hardening and release 1.0

**Goal.** A tool that can be trusted unattended, and a codebase ready for the
API package.

**Scope.**
- Performance check against NFR-7.1 (cold and warm flight cache), with page-size and
  concurrency tuning within the politeness limits.
- Disk cache: clean-up of expired entries, and a `--no-cache` / `--refresh`
  option.
- A logging review: one live run's JSON log is read end to end, checking that
  every warning in the report can be traced back to its request and decision
  in the log, and the gaps are fixed.
- A full user guide in the root README: install, configure (a reference for
  every YAML key), run, read the report, troubleshoot.
- A JSON report writer next to CSV (FR-5.5), as a first consumer for the
  frontend.
- A `live` test workflow in CI that runs on demand (manually triggered), so a
  WeRoad or Google format change is detected before a real run fails.
- Releases: each package bumps to `1.0.0` once its API is deliberately stable.

**Requirements.** NFR-5.3, NFR-7.1, FR-5.5, NFR-4.5.

**Definition of done.**
- [ ] NFR-7.1 is measured and recorded (cold and warm), and it is met.
- [ ] The README alone lets a new user produce a report from a fresh clone.
- [ ] The manually triggered live workflow is green.
- [ ] Every open question is closed, or explicitly deferred with a reason.
- [ ] Tags `weroad-catalog-v1.0.0`, `flight-search-v1.0.0` and
      `trip-evaluator-v1.0.0` exist with matching changelog sections.

---

## After 1.0 (not scheduled)

Recorded here so that the architecture keeps room for them. None is started
without a decision.

| Item | What | Where it plugs in |
|---|---|---|
| F1 REST API | `trip-api` package (FastAPI), asynchronous: `POST /evaluations` starts a job and returns its id; progress as a stream of server-sent events; `GET` for the result; `DELETE` to cancel (NFR-2.4) | New package depending on `trip-evaluator` |
| F2 Frontend | Asynchronous web table over F1: starts an evaluation, shows live progress and warnings, renders the result | Separate package or repo |
| F3 Second flight provider | SerpApi or Duffel | A new `FlightProvider` plus a registry entry |
| F4 AI agents | `trip-agents` package exposing the use cases as tools (MCP); optionally an LLM extractor as a fallback behind `MoneyPotExtractor` | New package; a new adapter behind an existing port (architecture.md §7) |
| F5 Price history and alerts | Stores each run's departures to track price changes and notify on new discounts | A new `RunRepository` port plus a scheduler entry point |
| F6 Entry requirements | For each trip, whether the configured nationality needs a visa or permit (FR-7) | A new `EntryRequirements` port plus an adapter, after its source passes the NFR-10 assessment |
| F7 Baggage and fare flexibility | Flight search with checked baggage and flexible (changeable/refundable) tickets as options (FR-4.8) | New fields in `FlightSearchRequest` and the config; providers that support them |
| F8 Relative value of time | Flight ranking that weighs a time difference relative to the flight's length (2 h matter on a 2-hour flight, little on a 14-hour one) (FR-4.6) | A new `FlightRanking` implementation selected in the config |
