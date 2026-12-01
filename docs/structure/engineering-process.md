# Engineering process

How we work on this repo: the environment, the git workflow, the checks that guard
`main`, how releases and changelogs are made, and how much testing each step needs.
[plan.md](plan.md) refers to this document in its common definition of done. Step 0
sets all of it up before any product code exists.

## 1. Self-contained environment

Nothing is installed into the system Python, and nothing depends on tools installed
globally, except `uv` itself.

| Piece | Where | Pinned by |
|---|---|---|
| Python 3.13 interpreter | Downloaded by `uv` (a standalone build), not the system 3.10 | `.python-version` |
| Virtual environment | `.venv/` at the repo root, **one for the whole workspace** (all packages installed in editable mode) | — (git-ignored, rebuilt by `uv sync`) |
| Runtime and dev dependencies (pytest, ruff, mypy, import-linter, pre-commit, hypothesis…) | `.venv/` | `uv.lock` (committed) |

A virtual environment is a private directory with its own interpreter link and
packages, so the project cannot break, or be broken by, anything else on the
machine. With `uv`, `uv sync --locked` builds `.venv` exactly as `uv.lock`
describes, and fails if the lock is out of date. That makes a fresh clone, CI and
your machine identical. Dev tools are listed in a `[dependency-groups]` section of
the root `pyproject.toml` (PEP 735), so their versions are locked like any other
dependency. Every command runs through the environment: `uv run pytest`, `uv run
ruff check`.

Each package also declares its own test dependencies in its own `dev` group
(today `pytest`). `uv run --package <pkg>` builds an environment holding only that
package and its declared dependencies, which is how CI proves that a package's
tests pass without its siblings (§3.2). The repository checks in `tools/devtools`
are not a package. They run with `PYTHONPATH=tools` (set in the hooks and the
workflows) and are tested and type-checked with everything else.

**The git hooks are installed by you, once per clone**
(`uv run pre-commit install --install-hooks`). An automated agent working in this
repository cannot install them: writing to `.git/hooks` is blocked by its sandbox,
because a hook is code that git runs automatically.

**Where the interpreter lives (decided in step 0, uv 0.13.10).** The Python
interpreter is installed by `uv` in its standard per-user folder
(`~/.local/share/uv/python/`), not inside the repo. `uv` has no project setting
for that folder. Its help for `uv python install --install-dir` says that
`UV_PYTHON_INSTALL_DIR` "will need to be set for subsequent operations", so an
in-repo interpreter would depend on an environment variable that every shell, IDE
and CI job must remember to set. The repo stays self-contained where it matters:
the exact Python version (`.python-version`), the environment (`.venv/`) and every
dependency (`uv.lock`) are defined in the repo, and `uv sync` downloads the pinned
interpreter automatically if it is missing.

Setup from a fresh clone:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # once per machine
uv sync --locked                                  # creates .venv with Python 3.13 and all dependencies
uv run pre-commit install --install-hooks         # activates the git hooks below
```

## 2. Git workflow

### 2.1 Branches

`main` is always releasable and is **protected**: nobody pushes to it directly.
All work happens on short-lived branches cut from the latest `main`:

| Prefix | For |
|---|---|
| `feat/<topic>` | A new capability |
| `fix/<topic>` | A bug fix |
| `refactor/<topic>`, `test/<topic>`, `docs/<topic>`, `chore/<topic>` | Changes that add no behaviour |
| `release/<package>-v<X.Y.Z>` | A release commit (§4) |

A branch reaches `main` only through a pull request whose checks are green (§3).
Merging uses **rebase and merge**. This keeps a linear history and preserves each
atomic commit as it is, instead of squashing several changes into one.

### 2.2 Commits: one change, one commit

A commit contains **exactly one logical change**, complete in itself: the code,
its tests, its changelog line and its docs. Rules:

- **Every commit passes all checks on its own.** No "fix tests" commit after a
  broken one. CI verifies this for every commit of a pull request (§3.3). This
  keeps `git bisect` reliable, since any commit can be checked out and works.
- **Conventional Commits** title: `type(scope): summary`, imperative, ≤ 72
  characters. Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`,
  `ci`, `build`, `release`. Scope is the package or area (`weroad-catalog`,
  `domain`, `ci`). A breaking change adds `!` (`feat(domain)!: …`) and a
  `BREAKING CHANGE:` footer. A hook validates the format (§3.1).
- **The body says why**, not what (the diff shows what), in at most a few lines.
- **TDD shows in the history.** A behaviour arrives as one commit containing both
  the test and the code that makes it pass. The red phase happens locally, not in
  the history, because a commit with a failing test would break the rule above.
- **Rework before merging.** Review fixes are folded into the commit they belong
  to (`git commit --fixup` then `git rebase --autosquash`), not appended as
  "address review" commits.

## 3. Checks: what runs, where and when

The same checks run locally and in CI from the same configuration, so "green on my
machine" and "green in CI" mean the same thing. Fast checks run often; slow ones
run before code reaches `main`.

```mermaid
flowchart LR
    C[git commit] -->|pre-commit hook| L1[format, lint,<br/>commit message,<br/>secrets, file hygiene]
    P[git push] -->|pre-push hook| L2[type check,<br/>import contracts,<br/>unit tests]
    P --> CI1[CI on branch push:<br/>all fast checks + tests]
    PR[pull request to main] --> CI2[CI gate:<br/>full suite per commit,<br/>coverage, mutation,<br/>changelog, audit]
    CI2 -->|all green + rebase merge| M[main]
    M --> CI3[CI on main:<br/>full suite again]
    T[tag pkg-vX.Y.Z on main] --> CD[release workflow]
```

### 3.1 Local hooks (`pre-commit`)

| Stage | Checks | Typical time |
|---|---|---|
| `commit-msg` | Conventional Commits format | instant |
| `pre-commit` | `ruff format`, `ruff check --fix`, trailing whitespace and end-of-file, YAML/TOML validity, merge-conflict markers, large-file guard, private-key detection, changelog/manifest consistency, `uv.lock` freshness, `actionlint` on workflow changes | seconds |
| `pre-push` | `mypy --strict`, `lint-imports` (package and layer contracts), the default `pytest` run (unit and contract tests, offline) | under a minute (target) |

### 3.2 CI on every push to any branch (GitHub Actions)

The same pre-commit checks, then the full offline test suite for each package on
its own (`uv run --package <pkg> pytest packages/<pkg>`), on Python 3.13.

### 3.3 CI gate on a pull request to `main` (required status checks)

Everything in §3.2, plus:

| Check | Fails when |
|---|---|
| **Every commit passes** | Any commit of the PR fails the fast checks or the unit tests (`git rebase --exec` over the PR's commits) |
| Coverage | Line and branch coverage under the thresholds in §5 |
| Mutation testing (domain and application) | Fewer than 90% of the mutants are killed. Zero mutants passes (nothing to mutate yet) |
| Changelog | A package's `src/` changed in a `feat`, `fix` or `perf` commit without a line under `## [Unreleased]` in its `CHANGELOG.md` |
| Version consistency | A manifest version has no matching `CHANGELOG.md` section |
| Commit messages | Any commit title breaks the convention |
| Dependency audit | `pip-audit` finds a known vulnerability in the locked dependencies |
| Secret scan | `gitleaks` finds a secret anywhere in the PR's commits |
| Lock freshness | `uv lock --check` fails (manifest changed without re-locking) |

Branch protection on `main` (set once in the GitHub repo settings, documented in
step 0): pull request required, all checks above required, linear history
required, no force push, no deletion.

### 3.4 CI on `main` after merge

The full suite runs again on the merged result, so that `main` is proven green as
it actually is. On a manually triggered run, the `live` tests also check the
external sources for format changes (plan step 8).

## 4. Releases and changelogs (CD)

There is no server to deploy to while the product is a command-line tool, so
"delivery" means **a versioned, reproducible release**. When the REST API exists,
CD gains a container build and a deployment job; the release mechanics below stay
the same.

### 4.1 Versions

Each package has its own semantic version (`MAJOR.MINOR.PATCH`) in its
`pyproject.toml`, the only place it is written. All packages start at `0.1.0`.
While they are `0.y.z`, a MINOR bump may break the API, so consumers pin
`>=0.y,<0.(y+1)`. A package goes to `1.0.0` when its public API is deliberately
stable (plan step 8). Only the public API counts: changing an internal `_module`
is never breaking.

### 4.2 Changelogs

Each package keeps a `CHANGELOG.md` in the [Keep a Changelog](https://keepachangelog.com/)
format. It opens with an `## [Unreleased]` section, followed by one section per
release with `Added / Changed / Deprecated / Removed / Fixed / Security`
subsections. Every user-visible change adds its line **in the same commit** as the
change (CI checks this, §3.3). A breaking change is marked **BREAKING** and says
what consumers must change. The changelog is written for a reader, not generated
from commit titles; the commit titles serve the history.

### 4.3 Making a release

1. Branch `release/<package>-v<X.Y.Z>` from `main`.
2. One commit, `release(<package>): v<X.Y.Z>`: move the `Unreleased` entries into a
   new `## [X.Y.Z] - YYYY-MM-DD` section, and set the same version in the
   package's `pyproject.toml`. If a lower package had a breaking release, update
   the consumers' version pins and changelogs in the same PR.
3. Pull request, CI gate, rebase merge.
4. Tag the merged commit on `main` with `<package>-v<X.Y.Z>` (package-prefixed, so
   that tags of different packages never collide) and push the tag.
5. The **release workflow** (triggered by the tag) checks that the tag matches the
   manifest version and an existing changelog section, runs the full suite, builds
   the wheel and source distribution (`uv build --package <package>`), and creates
   a GitHub Release whose notes are that changelog section, with the files
   attached.

Packages are released independently: only what changed gets a new version. The
"product" version users see is the `trip-evaluator` version, and its changelog
says which library versions it requires.

## 5. Testing: stable and rock solid at every step

Each step adds tests at every level that applies to it. A step is not done until
its tests meet the bars below (plan.md, common definition of done).

| Level | What it proves | Tools | Where |
|---|---|---|---|
| Unit | Each function and class behaves as specified, including edge cases and errors | `pytest` | All packages |
| Property-based | Invariants hold for **any** input, not only chosen examples (e.g. `AllOf` is order-independent; hints never change a selection) | `hypothesis` | Domain, criteria, policies, parsers |
| Contract | Every implementation of a port behaves the same (fake and real catalogue; every flight provider) | One shared `pytest` suite per port | Adapters, providers |
| Recorded-response | Parsing of real external responses, without network | Fixtures plus mocked transport (`respx`) | Clients and adapters |
| Golden file | The CSV and JSON reports are byte-for-byte as expected | A committed expected file | Report writers, acceptance |
| Acceptance | A whole use case from config to report, with in-memory fakes | `pytest` | Application |
| Mutation | The tests actually detect wrong code: small deliberate bugs ("mutants") are injected and each must make a test fail | `mutmut` | Domain and application |
| Live | The real external sources still look the way we expect | `pytest -m live`, on demand only | Clients and providers |

Thresholds enforced by CI:

| Scope | Line + branch coverage | Mutation score |
|---|---|---|
| `domain`, `application` | ≥ 95% | ≥ 90% of mutants killed |
| Adapters, libraries | ≥ 90% | — |
| Overall | ≥ 90% | — |

Further rules:

- **Every bug fix starts with a test that reproduces the bug.** It is committed
  together with the fix.
- **No sleeping, no real clock, no network in the default run.** Time and rate
  limits use an injected fake clock, and randomness uses fixed seeds. A flaky test
  is treated as a bug.
- **Tests are code.** Same lint, type-checking and review standards. Fixtures
  have names that say what they represent.
- **Warnings are errors** in the test run (`-W error`), so deprecations surface
  immediately.
- **Property tests are module-level functions,** not methods of a test class.
  Hypothesis rejects a test method whose class is created again when the suite
  reruns in the same process, which both `mutmut` and `pytest --count` do.
- **An equivalent mutant may survive** when no correct test can tell it from the
  original (it differs only for inputs the code rejects earlier). It is named,
  with the reason, in the step's status in plan.md.
- **Error tests check the whole message,** not one word of it. Validation messages
  reach the user (FR-6.2); in step 1, mutants that garbled a field name in a
  message survived until the tests matched the full text.

**How mutation testing is run (verified in step 0, mutmut 3.9 on Python 3.13).**
`mutmut` runs from `packages/trip-evaluator/` (its configuration is in that
package's `pyproject.toml`), because it sets up the import path itself only when the
source sits in `src/`. From the repository root, the tests would import the
editable install instead of the mutated copy, and every mutant would look
untested. mutmut 3 mutates code inside functions only, and skips decorated
functions. The CI gate (`python -m devtools mutation-gate`) scores the output of
`mutmut results --all true`. Since mutmut exits with code 1 when there is nothing to
mutate, the CI step accepts that case only together with mutmut's own "no test case
for any mutant" message and an empty result list.
