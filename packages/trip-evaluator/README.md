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

**Public API:** not yet defined (plan step 4). Everything importable from the
package root is public; modules whose name starts with `_` are internal.
