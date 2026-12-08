"""The entries of a paper directory, from memory while their inputs are unchanged."""

from collections.abc import Mapping
from types import MappingProxyType

from scholarfs.nodes.contents import contents
from scholarfs.nodes.folder import Child
from scholarfs.nodes.inputs import inputs
from scholarfs.nodes.kept import Kept
from scholarfs.nodes.marks import marks
from scholarfs.nodes.mount import Mount


def held(mount: Mount, key: str, *, entry: bool) -> Mapping[str, Child]:
    """Return the entries of the directory of ``key`` that ``contents`` gives.

    A kept build is used while the library state and the stat signature of
    each input are those of the build. The signatures are taken before the
    build, so a change during it rebuilds next time.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        entry: Whether the directory is an entry in a list view.

    Returns:
        The entries by name, read-only.
    """
    kept = mount.memory.papers.get((key, entry))
    if (
        kept is not None
        and kept.state is mount.store.state
        and kept.marks == marks(kept.paths)
    ):
        return kept.entries
    state, paths = mount.store.state, inputs(mount, key)
    signed = marks(paths)
    found = MappingProxyType(contents(mount, key, entry=entry))
    mount.memory.papers.put((key, entry), Kept(state, paths, signed, found))
    return found
