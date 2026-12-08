"""Size, paging, and lifetime limits."""

from dataclasses import dataclass

from scholarfs.names.scratch import SCRATCH
from scholarfs.settings.net import MIB


@dataclass(frozen=True)
class Limits:
    """Limits of listings, snapshots, and imports; times are seconds.

    :ivar page_size: Entries on one page of references, citations, or works.
    :ivar graph_ttl: How long a saved page stays fresh.
    :ivar max_query_dirs: Query snapshots kept in memory.
    :ivar bibtex_max_bytes: The largest BibTeX file imported.
    :ivar scratch_patterns: Shell patterns of editor scratch files.
    """

    page_size: int = 100
    graph_ttl: float = 30 * 86400.0
    max_query_dirs: int = 256
    bibtex_max_bytes: int = 16 * MIB
    scratch_patterns: tuple[str, ...] = SCRATCH
