# WIP: step 1 (domain model) built, review decisions pending

Hand-off for whoever (person or new session) picks this work up. It says what
is done, what state the tree is in, what the plan is and what to do next.
It lives only on `WIP/feat/domain-model`, one commit on top of
`feat/domain-model`; it must never reach `main`. Delete the branch (or drop
the commit) once the work below is picked up.

Facts here were checked on 2026-12-04 against the code, `git`, GitHub (`gh`)
and the docs, with `file:line` given where it matters. Anything that could not
be checked is under "Open points" at the end.

## Where things stand

The project is a backend that finds WeRoad trips worth booking: it selects
departures by discount (first), price, length, period and place, adds what the
advertised price leaves out (the *Cassa comune* and the flights from the user's
home airports) and writes a CSV, with a REST API and a web frontend planned
later. `ADR.md` is the owner's brief; `docs/structure/` turns it into
requirements, an architecture and a nine-step plan (0-8).

| Branch | Head | State |
|---|---|---|
| `main` = `origin/main` | `46e1ede` | Step 0 (workspace and quality toolchain), 15 commits. PR #1 merged by **rebase and merge** on 2026-12-01 |
| `feat/domain-model` = `origin/feat/domain-model` | `df2cd52` | Step 1 (domain model and the discount criterion), 22 commits on top of `main`, plus 3 doc fixes (`73400cb`..`df2cd52`). Pushed; the push CI run is green (run 47355340247). **No pull request opened yet** |
| `WIP/feat/domain-model` | this commit | `feat/domain-model` plus this file, pushed as `origin/WIP/feat/domain-model` |

**Step 1 is built and green, but not closed.** After the fixes from a first
review, a critical review of the whole step (2026-12-01) found no high-severity
defect, 2 medium and 11 low findings, and raised two product questions. The
owner was asked which findings to fix and how to answer the two questions; the
session ended before an answer. **That decision is the next thing to do**
(see "Finishing step 1").

## What is done

### Step 0: workspace and toolchain (on `main`)

| Commit | What |
|---|---|
| `6c53639` | `.gitignore` |
| `1ed9246` | `ADR.md` and the `docs/structure/` documents (requirements, architecture, data sources, process, plan, legend) |
| `901e354` | uv workspace with the three packages: `weroad-catalog`, `flight-search`, `trip-evaluator` (all `0.1.0`, skeletons except the logging below) |
| `47bb13e`, `a6dc5be` | `tools/devtools`: changelog, commit-title, changelog-line-per-commit, release-tag and mutation-gate checks, fully tested |
| `2edb569` | pre-commit, commit-msg and pre-push hooks (`.pre-commit-config.yaml`) |
| `e8e5dff`, `19d75a9` | Logging foundation in `trip_evaluator.adapters.logging`: console and per-run JSON-lines output, `run_id`/`stage` context across asyncio tasks, secret masking, 30-day retention |
| `c5b571c` | Per-package test dependencies, so each package's tests run alone |
| `454bac9` | mutmut mutation testing of the domain and application layers |
| `af418bb`, `189491a` | actionlint; CI (`.github/workflows/ci.yml`) and release (`release.yml`) workflows |
| `8046845`, `e07dcc6` | README, pull-request template, step 0 status in `plan.md` |
| `46e1ede` | CI fix: install the whole workspace before mutation testing |

Step 0's definition of done (`docs/structure/plan.md:114-155`) still has three
unticked items, all needing GitHub: a throwaway PR with a failing intermediate
commit must be blocked by the per-commit replay (`plan.md:124`); a `feat`
commit touching `src/` without a changelog line must be blocked (`:126`); the
release workflow must run once on a test tag (`:129`). **Branch protection on
`main` is not enabled**: `gh api .../branches/main/protection` answers
"Branch not protected (HTTP 404)", and squash and merge commits are still
allowed in the repo settings. The README lists the settings to apply
(`README.md`, "One-time GitHub settings").

### Step 1: domain model and the discount criterion (on `feat/domain-model`)

All in `packages/trip-evaluator/src/trip_evaluator/domain/`, standard library
only.

| Commits | What |
|---|---|
| `d4524bc` | Keep mutmut's `mutants/` copy out of pytest and mypy (`pyproject.toml` `norecursedirs`, mypy `exclude`) |
| `2e92dee`, `90be4fb`, `f8c8641` | `Money` and `Percentage`; value objects (`DateRange`, `Place`, `AirportCode`, `TripSlug`, `MoneyPot`, `MeetingInfo`, `AgeBracket`, `SalesStatus`, `Coordinator`, `Unrecognized`); entities `Trip`, `Departure`, `Traveller` |
| `53898b9`, `73ad438`, `9ac93b4` | `Criterion[S]`, `Verdict`, `AllOf`, `CatalogQueryHint`; `MinDiscount` (FR-2.1, inclusive); `AgeFits` (FR-2.9) and `BookableStatus` (FR-1.2) |
| `ccd9c5d`, `027359c` | A test that the domain imports only the standard library, also under mutmut |
| `05b14aa`, `debda01` | Step 1 design and definition-of-done status in `plan.md`; step 0 CI item ticked |
| `b292a83` .. `daa6c93` | Fixes from the first review: real slug with `--` accepted; every field type-checked; include-list only `SalesStatus`; coordinator name and link hidden in `repr`; plain-notation numbers; effective `__slots__`; criteria built from their YAML section (`criteria/sections.py`, `criteria/registry.py`); `VocabularyTally` |
| `8a25a99`, `8d4c6f2` | Whole-message error tests; wider property tests, including hint soundness over every registered criterion |
| `acb7a97` | Review and fixes recorded in `plan.md` |
| `73400cb` .. `df2cd52` | Doc fixes: the ADR's "Agentic AI" sentence completed with the owner's words (no AI agents for now; the architecture must allow adding them), SerpApi named as secondary flight provider in the `data-sources.md` §2.2 reasoning, step 0 status in `plan.md` updated after the merge |

Deviations from the plan, recorded with reasons in `plan.md:215-241`:
criteria judge a departure **or** a trip (the listing lacks the destination,
so trip details are fetched only for departures that survive);
`evaluate` returns a `Verdict` (keep and warn), not a bool; `RunWarning`
instead of `Warning`; extra value objects `Percentage`, `AirportCode`,
`Unrecognized`; registries build criteria from their YAML section through a
`CriterionEntry`; three registries (`DEPARTURE_CRITERIA`, `TRIP_CRITERIA`,
`ALWAYS_APPLIED_CRITERIA`, `criteria/registry.py:21-35`); `VocabularyTally`
added.

## Current state (run on 2026-12-04 at `acb7a97`)

| Check | Command | Result |
|---|---|---|
| Tests | `.venv/bin/python -m pytest -q` | 395 passed |
| Coverage | `.venv/bin/python -m pytest -q --cov` | 100% lines and branches (902 statements, 202 branches); 90% gate met |
| Lint | `.venv/bin/ruff check .` | All checks passed |
| Format | `.venv/bin/ruff format --check .` | 55 files already formatted |
| Types | `.venv/bin/mypy` (strict) | No issues in 55 source files |
| Import contracts | `.venv/bin/lint-imports` | 4 kept, 0 broken |
| Workflows | `.venv/bin/actionlint` | Clean |
| Lock | `uv lock --check` | Up to date |
| Changelogs | `PYTHONPATH=tools .venv/bin/python -m devtools check-changelogs` | Pass |
| Commit rules | `PYTHONPATH=tools .venv/bin/python -m devtools check-commits main feat/domain-model` | Pass |

Not re-run on 2026-12-04: mutation testing (recorded in `plan.md:202-205` as
733 of 734 mutants killed; the survivor, `"f"` to `"F"` in a format call, is
an equivalent mutant), `pytest --count 10`, and the per-package runs
(`uv run --package <pkg>`), which re-sync `.venv` to one package. CI runs the
per-commit replay, mutation, `pip-audit` and `gitleaks` only on a pull request,
so those have not yet run on step 1 on GitHub.

The git hooks are **not installed** in the original clone (`.git/hooks` holds
only samples), so nothing checked commit titles automatically there; install
them on the new machine (see "Resume").

## The plan

### Roadmap (`docs/structure/plan.md`)

| Step | Goal | Status |
|---|---|---|
| 0 | Workspace, hooks, CI, release pipeline, logging foundation | Merged; 3 GitHub-side DoD items and branch protection open |
| 1 | Domain model, criteria framework, `MinDiscount`, `AgeFits`, `BookableStatus` | Built and pushed; review decisions, PR and merge open |
| 2 | `weroad-catalog`: async `httpx` client for WeRoad's catalogue API, `pydantic` models, retries, rate limit, recorded fixtures, filter-format spike | Next; independent of step 1 |
| 3 | WeRoad adapter: maps to domain objects, Cassa comune and meeting-time extractors, corpus run | Needs 1 and 2 |
| 4 | Vertical slice: `weroad-eval run --config discount.yaml` writes the CSV (milestone M1) | Needs 3 |
| 5 | Remaining criteria (price, days, period, place) and server hints | After M1 |
| 6 | `flight-search`: provider spike, `FlightProvider` port, fast-flights primary | Independent; can run in parallel |
| 7 | Flight evaluation and estimated total (milestone M2) | Needs 5 and 6 |
| 8 | Hardening and 1.0 releases | Last |

Every step also meets the common definition of done (`plan.md:37-69`): TDD,
all applicable test levels, thresholds (domain and application ≥ 95% coverage
and ≥ 90% mutation score), offline default run, atomic commits each passing on
its own, merged through the PR gate by rebase, changelog line in the same
commit, docs updated, reviewed.

### Finishing step 1: the pending decisions

The owner was asked three questions; none is answered in the recorded
sessions. Ask again.

1. **Which findings to fix.** The recommendation was F1-F8, F10, F12, F13 and
   S7 now; F9 as a note in plan step 4; F11 not fixed. Alternatives offered:
   fix all, only F1 and F2, or none (record them in `plan.md`).
2. **Age rule (S1).** `AgeFits` compares one configured `traveller.age` with
   each departure's bracket, but a departure may be a year away and brackets
   most likely mean age at departure (not confirmed by WeRoad). Options:
   birth date and age at departure (recommended; changes FR-2.9 and FR-6.1),
   keep `age` with a general note in the report, or keep it as it is.
3. **Discount source (S2).** `MinDiscount` trusts WeRoad's
   `discountPercentage`. Options: trust it and warn when it differs from
   `(base - price) / base` by more than a point (recommended), compute it from
   the prices, or keep today's behaviour.

The findings, each re-checked against the code at `acb7a97` (none is fixed
yet):

| ID | Sev. | Finding | Where |
|---|---|---|---|
| F1 | medium | `AllOf` neither copies nor checks `criteria`: built from a generator, `hint()` consumes it and every later `evaluate()` keeps everything; a passed list stays shared with the caller | `criteria/framework.py:78-104` (no `__post_init__`) |
| F2 | medium | `from_section` stops at the first problem and names only the first unknown key, so step 4 cannot report every error (FR-6.2) | `criteria/sections.py:71-74`, `:76-84` |
| F3 | low | A bug in a registry entry (wrong keyword) surfaces as a user config error, because `TypeError` from `build` is caught | `criteria/sections.py:85-88` |
| F4 | low | `Money` `+`/`-` use the ambient `decimal` context, so a low precision rounds silently | `money.py:48-60` |
| F5 | low | `AgeFits(32)` is accepted (no field check) and fails only at the first bracketed departure | `criteria/always_applied.py:27-47` |
| F6 | low | `Verdict`, `CatalogQueryHint`, `AllOf`, `UnrecognizedValue` do not check their fields; `CatalogQueryHint("false")` counts as true | `criteria/framework.py:16-30`, `:38`; `vocabulary.py:22` |
| F7 | low | No single mapping from a raw WeRoad code to `SalesStatus` or `Unrecognized`; `Unrecognized("WAITING_LIST")` is accepted | `values.py:227-241` |
| F8 | low | `VocabularyTally` counts a departure twice if recorded twice (possible when pages shift during a scan) | `vocabulary.py:53-55` |
| F9 | low | `dataclasses.asdict(departure)` exposes coordinator data; today's logging goes through `repr`, which hides it | later: note in plan step 4 |
| F10 | low | `require_text` accepts invisible text (a zero-width space) and keeps padding (`" Portogallo "`) | `_checks.py:90-94` |
| F11 | low | Plain-notation formatting of an extreme exponent builds a huge string; unreachable from YAML or WeRoad | recommended: no fix |
| F12 | low | Some messages are not user-facing (`not NoneType` for an empty YAML value; currency mismatch does not name `price`/`base_price`) | `entities.py` `Departure.__post_init__` |
| F13 | low | A 131-character line in the changelog | `packages/trip-evaluator/CHANGELOG.md:19` |
| S3 | open | The real type of WeRoad's departure `id` is unknown; the domain requires text | step 2 |
| S7 | low | "No discount" has two forms, `None` and `Percentage(0)`; the report would print "0%" | `entities.py:111` |

The review also listed test gaps that the fixes should close: the type checks
behind F1, F5 and F6, the double count (F8), the rounding context (F4), two
errors in one section (F2); `test_fr_2_8_…` checks only key names and should
be renamed; the vocabulary test should compare whole warnings. Its hint
soundness property models the server as "returns every departure with a
discount above 0", which step 2 must confirm.

After the fixes: re-run the full gate, open the step 1 PR from
`feat/domain-model` with the template's checklist, let CI run the PR-only
jobs, and merge by rebase.

### Step 2 (next): the `weroad-catalog` client

Goal and scope from `plan.md:245-279`: `WeRoadCatalogClient` (async, `httpx`)
with `search_tours`/`iter_tours`, `get_travel`, `iter_travel_tours`;
`pydantic` models of the fields in `data-sources.md` §1 (unknown fields
ignored, a missing required field raises `CatalogSchemaError`); pagination,
timeouts, bounded retries with backoff, rate limiter, the documented user
agent `WeRoadEvaluation/<version> (+<project URL>)` (NFR-10.3); recorded
fixtures trimmed to a few records with invented coordinator data (NFR-8.4);
a spike to establish the working formats of the `POST /tours` filters and the
full `salesStatus`/`ageBadge` vocabularies.

Definition of done: each endpoint tested on recorded fixtures with a mocked
transport (`respx`); retry tests (503 then 200 succeeds, 404 not retried,
persistent timeout fails after N attempts); rate limiter tested with a fake
clock; a schema-drift test naming the missing field; one `live` smoke test
run once and passing; the filter table in `data-sources.md` §1.1 updated.

Inputs the step should settle (from the reviews and the knowledge notes): the
departure `id` type (S3); whether `discounted: true` returns departures
without a promotion label; `basePrice` reported `null` on undiscounted
departures, while `Departure.base_price` is a required `Money`
(`entities.py:110`); coordinator records with only a first name; whether a
page-size parameter exists.

## Next steps

1. Ask the owner the three step 1 questions above; record the answers in
   `requirements.md` (FR-2.9/FR-6.1 if the age rule changes) and `plan.md`.
2. Fix the chosen findings on `feat/domain-model`, test first, one commit per
   change, then re-run the gate (tests, coverage, ruff, mypy, lint-imports,
   mutation from `packages/trip-evaluator`, `pytest --count 10` on the new
   tests, `devtools check-commits main HEAD`).
3. Push, open the step 1 PR, wait for the PR-only jobs, merge by rebase.
4. Close step 0 on GitHub: enable branch protection as in the README, then
   the two throwaway PRs and the test release tag (`plan.md:124-131`).
5. Ask the owner whether WeRoad has answered the permission request
   (NFR-10.5) before step 2 sends any request to WeRoad.
6. Start step 2 on a new `feat/` branch from the updated `main`; step 6 can
   start in parallel.

## Things to know before touching the code

**Working agreements with the owner.**

- **Respect each site's terms of use**, not only `robots.txt`. Read and quote
  the terms in `data-sources.md` (NFR-10.1) before scripting requests to any
  source, use an honest, documented user agent, and count exploratory probing
  as automated access.
- **WeRoad's terms forbid automated access and collection** (and storing
  content), except single pages fetched at a user's request by a documented
  user agent (`data-sources.md` §1.4). A bulk download was stopped on
  2026-11-29 for this reason. The owner decided to set the terms aside for now
  and wrote to WeRoad for permission (NFR-10.5, Q11); meanwhile keep the load
  minimal: rate limits, persistent cache, trusted pre-filters, honest user
  agent, user notice (FR-5.6). Revisit before sharing or publishing the tool.
- fast-flights impersonates a Chrome browser to Google; that is a recorded,
  owner-approved exception to NFR-10.3.
- **A critical review closes every task** before pushing: an independent
  review plus self-critique and a test analysis; the owner picks which
  findings to fix, and nothing is fixed before that choice.
- Routine local steps need no sign-off; pushing, merging, rewriting history
  and opening PRs need the owner's explicit go.

**Process rules learned in steps 0 and 1** (also in
`engineering-process.md` §2.2 and §5):

- Commit titles: Conventional Commits, ≤ 72 characters, scoped types such as
  `feat(trip-evaluator):`. A `feat`/`fix`/`perf` commit touching a package's
  `src/` needs its changelog line under `## [Unreleased]` in the same commit.
  Without hooks, check by hand:
  `PYTHONPATH=tools uv run python -m devtools check-commits main HEAD`.
- CI replays each PR commit with the **head's** check commands, so commands
  must not name paths; paths live in the tool configuration (`[tool.mypy]
  files`).
- `astral-sh/setup-uv` has no moving major tag: pin full versions
  (`v10.4.0`); actionlint does not check that a tag exists.
- In CI, `uv sync` from a member folder skips the root dev tools; sync from
  the repo root.
- mutmut runs from `packages/trip-evaluator/`, not the root; its leftover
  `mutants/` copy is ignored by pytest and mypy. Property tests must be
  module-level functions (Hypothesis rejects class methods under in-process
  reruns). Error tests match the whole message (`^...$` with `re.escape`).
- Runtime type checks on typed fields look unreachable to `mypy --strict`;
  they live in `domain/_checks.py` helpers that take `object`.
- Server filters lie by name: `{"discountFrom": 20}` still returned 4%
  discounts; `{"discounted": true}` works. Server filters only reduce the
  download; the domain re-checks every rule, and a hint must never hide a
  departure its criterion would keep (FR-2.7).

**Environment.**

- The system `python3` is 3.10; project code needs 3.13 from `.venv`.
  One-off scripts run with the system Python must avoid 3.12-only syntax.
- Ubuntu's `gh` 2.4.0 lacks newer flags (`--git-protocol`); in WSL, log in
  with `BROWSER=/mnt/c/Windows/explorer.exe gh auth login --hostname
  github.com --web`.
- Where `~/.cache/uv` is not writable, set `UV_CACHE_DIR` to a writable
  folder.

**Prior art (searched 2026-11-29).** No existing tool covers the ADR scope.
The closest, a small public project by the GitHub user `95gas`, scrapes
weroad.it pages without the Cassa comune or the meeting time. weroad.it is a Nuxt site backed
by a public JSON API (`api-catalog.weroad.it`). Flight sources: fast-flights
(free Google Flights scraper), SerpApi (250 free searches a month), Duffel;
Amadeus Self-Service closed on 2026-07-17; Kiwi Tequila and Skyscanner are
partner-only.

**Knowledge notes** (in the owner's OneDrive folder
`Knowledge/WeRoadEvaluation/`, reached from the clone through a git-ignored
symlink, never versioned):

| Note | Covers |
|---|---|
| `weroad-data-api.md` | The Nuxt payload, the API endpoints and fields, filter pitfalls, the terms clause |
| `howto_probe-weroad-api.md` | Finding the API host and calling `/tours` and `/travels/{slug}` by hand |
| `weroad-meeting-times.md` | 356 of 357 trips state a day-1 meeting time; median 18:00; sets the flight defaults |
| `ci-commit-replay-and-action-tags.md` | The replay, action-tag and uv member-sync CI pitfalls |
| `mutation-testing-pitfalls.md` | mutmut 3 pitfalls and commands |
| `domain-selection-design.md` | `Criterion[S]`, verdicts, hint soundness, registries, vocabulary tally |

## Branches to keep or delete

| Branch | Head | Still needed? |
|---|---|---|
| `backup/domain-model-pre-reword` | `35541ba` | No. Step 1 before the reword of `03b5c9b`'s 77-character title; same tree as `acb7a97` |
| `backup/domain-model-pre-rebase` | `c89107c` | No. Step 1 after the reword, before the rebase onto the merged `main`; same tree as `acb7a97` |
| `backup/workspace-setup-pre-rewrite` | `49caad8` | No. Step 0 before the history rewrite (mypy paths in config, `setup-uv` pin); PR #1 is merged |
| `chore/workspace-setup`, `origin/chore/workspace-setup` | `2b7d380` | No. Same tree as `main`; landed by rebase, so the hashes differ |

The three backups are local only and do not travel. Deleting any of them, and
the remote `chore/workspace-setup`, is the owner's call.

## Local-only state that does not travel

- `.venv/`, caches (`.mypy_cache`, `.ruff_cache`, `.pytest_cache`,
  `.hypothesis`, `.import_linter_cache`, `.coverage`) and
  `packages/trip-evaluator/mutants/`: rebuilt by the commands below.
- `data/weroad/travels/`: 357 trip-detail JSON files (42 MB) from the
  stopped 2026-11-29 download, git-ignored, used to check the value objects
  against real data. Re-downloading them would repeat the bulk collection the
  terms forbid; copy them by hand if needed, under the owner's decision.
- The git-ignored symlink to the OneDrive knowledge notes: recreate it on
  the new machine.
- Environment variables: none is read by the code yet. Future provider keys
  come from environment variables, never from YAML (FR-6.4).

## Resume

```bash
git clone git@github.com:VennittiAndrea/WeRoadEvaluation.git && cd WeRoadEvaluation
git fetch origin && git switch WIP/feat/domain-model     # once pushed; work itself continues on feat/domain-model
curl -LsSf https://astral.sh/uv/install.sh | sh          # once per machine; uv >= 0.13
uv sync --locked                                         # .venv with Python 3.13 and all locked tools
uv run pre-commit install --install-hooks                # commit-msg, pre-commit and pre-push hooks
uv run pytest -q                                         # expect 395 passed
uv run pytest -q --cov && uv run ruff check . && uv run mypy && uv run lint-imports
```

## Open points

- **The three step 1 questions are unanswered** in the recorded sessions;
  they may have been answered elsewhere. Ask.
- **WeRoad's answer** to the permission request is not recorded anywhere.
- **Review fixes as separate commits.** `engineering-process.md` §2.2 says
  review fixes are folded into the commit they belong to (`--fixup`,
  `--autosquash`); step 1 added them as separate `fix`/`refactor`/`test`
  commits. Whether to fold them before the PR is not discussed in the
  sources (inference from comparing the history with the rule).
- **`basePrice` null on undiscounted departures** comes from the critical
  review's scan of the stored data, not re-checked here; the stored files are
  trip details, so where those departures came from is unclear. Step 2 should
  confirm it on fixtures.
- The meeting-time statistics cover 357 of 553 trips; plan step 3's corpus
  run confirms or corrects them.
