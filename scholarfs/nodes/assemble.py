"""The mount state built from its parts."""

from functools import partial
from pathlib import Path

from scholarfs.fs.journal import Journal
from scholarfs.jobs.background import Background
from scholarfs.jobs.planner import Planner
from scholarfs.jobs.queue import Queue
from scholarfs.net.api import Api
from scholarfs.nodes.equip import equip
from scholarfs.nodes.memo import Memo
from scholarfs.nodes.memory import Memory
from scholarfs.nodes.mount import Mount
from scholarfs.openalex.content import Content
from scholarfs.pdf.fetcher import Fetcher
from scholarfs.pdf.guarded import Guarded
from scholarfs.pwc.client import Client
from scholarfs.refs.resolver import Resolver
from scholarfs.search.ages import Ages
from scholarfs.search.fetch import fetch
from scholarfs.search.searches import Searches
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store
from scholarfs.store.layout import Layout
from scholarfs.store.locks import Locks


def assemble(
    store: Store,
    api: Api,
    settings: Settings,
    *,
    point: Path,
    background: bool = False,  # prr: noqa: PRR026
    pwc: Client | None = None,
    hub: Api | None = None,
    content: Content | None = None,
) -> Mount:
    """Return the mount state of the library that ``store`` holds.

    Args:
        store: The opened library.
        api: The S2 client.
        settings: The settings in effect.
        point: The mountpoint; made absolute.
        background: Whether background requests run; they need an API key.
        pwc: The Papers with Code client; ``None`` leaves its root out.
        hub: The Hugging Face client; it needs ``pwc``, and ``None`` leaves
            its root out.
        content: The OpenAlex content API; ``None`` leaves it out.

    Returns:
        The mount state.
    """
    layout = Layout(store.root)
    locks = Locks()
    searches = Searches(
        partial(fetch, api, layout),
        size=settings.limits.max_query_dirs,
        ages=Ages(settings.net.failure_ttl, settings.cache.list_cache_ttl),
        clock=store.clock,
    )
    return Mount(
        store,
        Resolver(api, layout, store),
        settings,
        str(point.absolute()),
        Journal(),
        Fetcher(settings.net, Guarded(), locks, content=content),
        locks,
        Background(
            Planner(settings.recs.recommendation_debounce, active=background),
            Queue(layout.jobs, Planner(0.0, active=background), store.clock),
        ),
        Memory(
            searches,
            Memo(
                settings.cache.node_cache_bytes,
                settings.cache.list_cache_ttl,
                timer=lambda: store.clock().timestamp(),
            ),
        ),
        None if pwc is None else equip(layout, pwc, settings, hub=hub),
    )
