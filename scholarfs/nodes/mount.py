"""Everything the nodes of one mount read."""

from dataclasses import dataclass

from scholarfs.fs.journal import Journal
from scholarfs.pdf.fetcher import Fetcher
from scholarfs.jobs.background import Background
from scholarfs.nodes.memory import Memory
from scholarfs.nodes.providers import Providers
from scholarfs.refs.resolver import Resolver
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store
from scholarfs.store.layout import Layout
from scholarfs.store.locks import Locks


@dataclass(frozen=True)
class Mount:  # pylint: disable=too-many-instance-attributes
    """The state and clients of one mount.

    :ivar store: The labels, aliases and history.
    :ivar resolver: Turns references into canonical paper IDs; holds the S2 client.
    :ivar settings: The settings in effect.
    :ivar point: The absolute mountpoint; link targets start with it.
    :ivar journal: The errors and warnings of this session.
    :ivar pdfs: Saves remote-only PDFs at their first open.
    :ivar locks: Serialize the updates of each paper.
    :ivar background: The recommendation refreshes and the job queue.
    :ivar memory: The searches and paper directories of this session.
    :ivar providers: The catalog providers; ``None`` mounts S2 alone.
    """

    store: Store
    resolver: Resolver
    settings: Settings
    point: str
    journal: Journal
    pdfs: Fetcher
    locks: Locks
    background: Background
    memory: Memory
    providers: Providers | None = None

    @property
    def layout(self) -> Layout:
        """The paths under ``data/``; the resolver holds them."""
        return self.resolver.layout
