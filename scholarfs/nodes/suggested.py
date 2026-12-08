"""The recommendations that a collection shows now."""

from scholarfs.nodes.mount import Mount
from scholarfs.recs.published import published
from scholarfs.recs.result import Result


def suggested(mount: Mount, name: str) -> tuple[Result | None, list[str]]:
    """Return the published result of collection ``name`` and the IDs it shows.

    A paper that the collection labels leaves the list at once, also when
    it was labelled after the result was generated.

    Args:
        mount: The mount.
        name: The collection.

    Returns:
        The result, or ``None`` before the first one, and the shown IDs in
        provider order.
    """
    result = published(mount.layout, name)
    found = mount.store.state.collections.get(name)
    if result is None or found is None:
        return result, []
    return result, [k for k in result.ids if k not in found.papers]
