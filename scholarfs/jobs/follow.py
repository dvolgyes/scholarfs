"""The ``references`` job: every page of outgoing references and their bibliography."""

from errno import ENOENT

from scholarfs.errors import FsError
from scholarfs.graph.cite import MEDIA, cite
from scholarfs.graph.page import page
from scholarfs.graph.spot import Spot
from scholarfs.graph.views import REFERENCES
from scholarfs.jobs.missed import missed
from scholarfs.nodes.mount import Mount
from scholarfs.stamp import stamp
from scholarfs.store.asset import Asset
from scholarfs.store.save import SOURCE


def follow(mount: Mount, key: str) -> None:
    """Save the pages of references of ``key`` up to the last, then its bibliography.

    Saved fresh pages cost no request, so a job that failed resumes at the
    first missing page, and no edge is saved twice. After a failure the
    bibliography covers the saved pages and says that they are partial,
    and the queue tries the job again. A paper that S2 does not know
    records the references as unavailable.

    Args:
        mount: The mount.
        key: The canonical paper ID.

    Raises:
        FsError: The errno of a failed request.
    """
    at = stamp(mount.store.clock())
    spot = Spot(key, REFERENCES)
    try:
        while page(mount, spot, urgent=False).next is not None:
            spot = spot.turn(1)
    except FsError as exc:
        if exc.code != ENOENT:
            raise
        path = mount.layout.file(key, "-references.bib")
        asset = Asset("semantic-scholar", f"{SOURCE}{key}/references", at, MEDIA)
        missed(mount, key, path, asset.failure("unavailable", exc.message))
    finally:
        with mount.locks[key]:
            cite(mount.layout, key, at)
