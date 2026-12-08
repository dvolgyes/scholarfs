"""The entries of one page of a PwC paper feed."""

from functools import partial

from scholarfs.disk.dump import dump
from scholarfs.names.entry import entry
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcmembers import pwcmembers
from scholarfs.nodes.pwcpaper import pwcpaper
from scholarfs.nodes.pwcsheet import pwcsheet
from scholarfs.pwc.ranked import ranked
from scholarfs.pwc.ranking import ranking
from scholarfs.pwc.view import view

LAST = 25


def pwcfeedpage(
    mount: Mount, kind: str, slug: str | None, name: str, number: int
) -> dict[str, Child]:
    """Return the ranked paper directories, ``ranking.json``, ``@next`` and ``@prev``.

    Page ``n`` numbers its ranks from ``100(n-1)+1``. A root feed keeps
    the papers with a tag of its kind. Each entry is the PwC paper
    directory, so its files open without another level. ``ranking.json``
    changes as a root feed resolves more records, so it opens with
    direct I/O.

    Args:
        mount: The mount.
        kind: ``tasks`` or ``methods``.
        slug: The named entity; ``None`` for the root feed.
        name: The feed name.
        number: The filesystem page, from 1.

    Returns:
        The entries by name.
    """
    page = pwcsheet(mount, kind, slug, name, number)
    rows, unresolved = page.data["rows"], list[str]()
    if slug is None:
        rows, unresolved = pwcmembers(mount, kind, rows)
    standing = ranked(rows, 100 * (number - 1) + 1)
    shown = view(kind, slug, name, number, page.data["requested"])
    ids = [str(row["id"]) for _, row in standing]
    found: dict[str, Child] = {
        entry(f"{rank:08d} - {key}", row.get("title")): pwcpaper(mount, key)
        for (rank, row), key in zip(standing, ids, strict=True)
    }
    found["ranking.json"] = Blob(
        make=partial(dump, ranking(shown, page, ids, unresolved))
    )
    home = f"{mount.point}{shown['path']}"
    if page.data["more"] and number < LAST:
        found["@next"] = Link(f"{home}/@page/{number + 1:04d}")
    if number > 1:
        found["@prev"] = Link(home if number == 2 else f"{home}/@page/{number - 1:04d}")
    return found
