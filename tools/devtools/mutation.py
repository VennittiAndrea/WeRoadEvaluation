"""Score a mutation-testing run from the output of ``mutmut results --all true``."""

import re
from dataclasses import dataclass

_RESULT_LINE = re.compile(r"^\s*(?P<name>\S+): (?P<status>[a-z ]+)$")
_IGNORED_STATUSES = frozenset({"skipped"})


@dataclass(frozen=True)
class MutationReport:
    """How many mutants the tests detected."""

    total: int
    killed: int
    not_killed: list[str]

    @property
    def score(self) -> float:
        """Percentage of mutants killed; 100 when there was nothing to mutate."""
        return 100.0 if self.total == 0 else 100.0 * self.killed / self.total


def parse_mutmut_results(output: str) -> MutationReport:
    """Count the mutants by outcome; any outcome other than ``killed`` is a gap."""
    killed, not_killed = 0, []
    for line in output.splitlines():
        match = _RESULT_LINE.match(line)
        if match is None or match["status"] in _IGNORED_STATUSES:
            continue
        if match["status"] == "killed":
            killed += 1
        else:
            not_killed.append(line.strip())
    return MutationReport(total=killed + len(not_killed), killed=killed, not_killed=not_killed)
