"""The scheduler of each PDF host."""

import threading

from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate

ARXIV = 3.0


class Hosts:  # pylint: disable=too-few-public-methods
    """Gives each host one download at a time, and arXiv one request per 3 s.

    :ivar lock: Guards ``gates``.
    :ivar gates: The gate of each host seen.
    """

    lock: threading.Lock
    gates: dict[str, Gate]

    def __init__(self) -> None:
        """Create an empty table."""
        self.lock = threading.Lock()
        self.gates = {}

    def gate(self, host: str) -> Gate:
        """Return the gate of ``host``, created at its first use."""
        with self.lock:
            found = self.gates.get(host)
            if found is None:
                arxiv = host == "arxiv.org" or host.endswith(".arxiv.org")
                budget = Budget(interval=ARXIV if arxiv else 0.0, slots=1)
                found = self.gates[host] = Gate(budget)
            return found
