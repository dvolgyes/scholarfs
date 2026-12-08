"""Everything the nodes of one mount read."""

from dataclasses import dataclass

from scholarfs.fs.journal import Journal
from scholarfs.refs.resolver import Resolver
from scholarfs.search.searches import Searches
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store
from scholarfs.store.layout import Layout


@dataclass(frozen=True)
class Mount:
    """The state and clients of one mount.

    :ivar store: The labels, aliases and history.
    :ivar layout: The paths under ``data/``.
    :ivar resolver: Turns references into canonical paper IDs; holds the S2 client.
    :ivar searches: The query snapshots of this session.
    :ivar settings: The settings in effect.
    :ivar point: The absolute mountpoint; link targets start with it.
    :ivar journal: The errors and warnings of this session.
    """

    store: Store
    layout: Layout
    resolver: Resolver
    searches: Searches
    settings: Settings
    point: str
    journal: Journal
