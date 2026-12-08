"""One recommendation refresh of a collection."""

import dataclasses

from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.recs.ask import ask
from scholarfs.recs.publish import publish
from scholarfs.recs.published import published
from scholarfs.recs.result import FRESH, STALE, Result
from scholarfs.stamp import stamp
from scholarfs.state.view import Kind
from scholarfs.store.keep import keep


def refresh(mount: Mount, name: str) -> None:
    """Ask S2 for the recommendations of collection ``name`` and publish them.

    A fresh result that answers the current sample and is younger than
    ``recommendation_ttl`` stays, and no request is sent. Zero positives
    give an empty result without a request. The candidates keep their
    provider order, once each, without the papers that the collection
    labels. A result is published only while its input revision still
    matches; a failure keeps the last list and marks it stale.

    Args:
        mount: The mount.
        name: The collection.
    """
    store, layout, recs = mount.store, mount.layout, mount.settings.recs
    found = store.state.collections.get(name)
    if found is None:
        return
    revision = found.sample_revision
    old = published(layout, name)
    if old and not old.due(revision, store.clock(), recs.recommendation_ttl):
        return
    try:
        advice = ask(mount.resolver.api, found, recs.recommendation_count)
    except FsError as exc:
        mount.journal.add(
            f"/collections/{name}{Kind.RECOMMENDATION}", exc.code, exc.message
        )
        publish(layout, name, dataclasses.replace(old or Result(), status=STALE))
        return
    ids = [
        k for k in dict.fromkeys(keep(layout, advice.papers)) if k not in found.papers
    ]
    result = Result(revision, stamp(store.clock()), FRESH, tuple(ids), advice.dropped)
    with store.mutex:
        current = store.state.collections.get(name)
        if current is not None and current.sample_revision == revision:
            publish(layout, name, result)
