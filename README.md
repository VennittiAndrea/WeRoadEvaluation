# WeRoadEvaluation

Find the WeRoad trips worth booking: select departures by discount, price, length,
period and destination, add what the advertised price leaves out (the *Cassa
comune* and the flights from your home airports), and write the result as a table.

> Unofficial tool, not affiliated with WeRoad. Prices and availability are
> indicative; book on [weroad.it](https://www.weroad.it).

The design and the plan are in [docs/structure/](docs/structure/README.md). This
README covers working on the code.

## Setup

Requirements: Linux or macOS, `git`, and [uv](https://docs.astral.sh/uv/) ≥ 0.13.

```bash
uv sync --locked                                # .venv with Python 3.13 and every locked dependency
uv run pre-commit install --install-hooks       # git hooks: commit-msg, pre-commit, pre-push
```

`uv sync` downloads the pinned Python (`.python-version`) if it is missing. Nothing
is installed outside the repository except that interpreter, in uv's own folder.

## Everyday commands

| Command | What it does |
|---|---|
| `uv run pytest` | All offline tests (live tests are excluded) |
| `uv run pytest --cov` | The same, with branch coverage and the 90% gate |
| `uv run pytest -m live` | Only the tests that call real external services |
| `uv run --package <pkg> pytest packages/<pkg>` | One package's tests with only its own dependencies |
| `uv run ruff check . && uv run ruff format .` | Lint and format |
| `uv run mypy` | Strict type checking |
| `uv run lint-imports` | Package and layer dependency rules |
| `uv run pre-commit run --all-files` | Every pre-commit hook on every file |
| `cd packages/trip-evaluator && uv run mutmut run` | Mutation testing of the domain and application layers |

## Repository layout

| Path | Contents |
|---|---|
| `packages/weroad-catalog` | Client for WeRoad's catalogue API |
| `packages/flight-search` | Provider-neutral flight search |
| `packages/trip-evaluator` | The application: domain, use cases, adapters, CLI |
| `tools/devtools` | Repository checks used by the hooks and CI (`python -m devtools --help`, with `PYTHONPATH=tools`) |
| `docs/structure` | Requirements, architecture, data sources, process, plan |

## How changes reach `main`

Work on a `feat/…` or `fix/…` branch, one logical change per commit with a
[Conventional Commits](https://www.conventionalcommits.org/) title, and open a pull
request. CI replays every commit, and runs the coverage and mutation gates, a
dependency audit and a secret scan. `main` only accepts rebase merges of green pull
requests. The full process, including releases, is in
[engineering-process.md](docs/structure/engineering-process.md).

### One-time GitHub settings

Branch protection cannot be set from the repository files. In **Settings →
Branches → Add rule** for `main`:

- Require a pull request before merging.
- Require status checks to pass: `Lint, types, contracts, tests`, the three
  `Tests of … alone` jobs, `Dependency audit and secret scan`, `Every commit passes on
  its own` and `Mutation testing (90% killed)`.
- Require linear history; allow only **Rebase and merge** (Settings → General →
  Pull Requests).
- Do not allow force pushes or deletions.
