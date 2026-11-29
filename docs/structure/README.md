# Project structure documents

These documents turn [ADR.md](../../ADR.md) into a buildable plan. Read them in
this order:

1. [data-sources.md](data-sources.md): where each piece of information comes
   from (WeRoad's catalogue API, flight providers), verified against the live
   sites.
2. [requirements.md](requirements.md): functional and non-functional
   requirements with IDs, and the open questions with their proposed defaults.
3. [architecture.md](architecture.md): packages, layers, ports, main flow,
   extension points (REST API, frontend, AI agents), error handling.
4. [plan.md](plan.md): the steps, each with its scope, the requirements it
   covers and its definition of done.

[engineering-process.md](engineering-process.md) defines how we work: the
self-contained environment, the git workflow and commit rules, the CI gate on
`main`, releases and changelogs, and the testing bar.

[legend.md](legend.md) defines the terms used everywhere, including how
WeRoad's vocabulary (travel, tour) maps to ours (trip, departure).
