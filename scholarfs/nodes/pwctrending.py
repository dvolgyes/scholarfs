"""The ``trending-tasks/`` or ``trending-methods/`` directory."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.trend import trend


def pwctrending(mount: Mount, kind: str) -> dict[str, Blob]:
    """Return ``ranking.json``, which explains the missing coverage.

    Listing sends no request; opening the file reads the advertised tools.
    """
    return {
        "ranking.json": Blob(
            make=lambda: dump(trend(kind, sorted(equipped(mount).pwc.tools())))
        )
    }
