"""The entries of a collection view."""

from scholarfs.names.entry import entry
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.paper import paper
from scholarfs.nodes.suggested import suggested
from scholarfs.nodes.title import title
from scholarfs.state.view import Kind, View


def members(mount: Mount, shown: View) -> dict[str, Folder]:
    """Return one entry directory per paper that ``shown`` lists.

    The recommendation view lists the published result at once; when that
    result is missing, outdated or old, a background refresh is planned (D20).
    """
    found = mount.store.state.collections.get(shown.collection)
    if found is None:
        return {}
    if shown.kind is Kind.RECOMMENDATION:
        result, ids = suggested(mount, shown.collection)
        ttl = mount.settings.recs.recommendation_ttl
        if result is None or result.due(
            found.sample_revision, mount.store.clock(), ttl
        ):
            mount.background.refresh.wake(shown.collection)
    else:
        ids = found.ids(shown.target())
    return {entry(key, title(mount, key)): paper(mount, key, entry=True) for key in ids}
