"""Import a BibTeX drop as one transaction (D17)."""

from errno import EFBIG, EINVAL
from functools import partial

from scholarfs.bib.claim import Claim
from scholarfs.bib.parse import parse
from scholarfs.bib.resolve import resolve
from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.state.event import Event
from scholarfs.state.gestures.admit import admit
from scholarfs.state.view import View
from scholarfs.store.keep import keep


def accept(mount: Mount, dest: View, data: bytes) -> list[Event]:
    """Give every paper that the bibliography ``data`` names the label of ``dest``.

    The file carries no identity in its name. Every entry must resolve
    before anything changes; DOIs and arXiv IDs cost one batch lookup, made
    before the commit lock is taken. Bytes that are not UTF-8 are replaced,
    because identifiers are ASCII.

    Args:
        mount: The mount.
        dest: The view that receives the drop.
        data: The file content.

    Returns:
        The committed events.

    Raises:
        FsError: ``EFBIG`` above ``bibtex_max_bytes``; ``EROFS`` for the
            recommendation view; ``EINVAL`` for text without entries or an
            entry without one identity; ``EIO`` when the provider fails.
    """
    limit = mount.settings.limits.bibtex_max_bytes
    if len(data) > limit:
        raise FsError(EFBIG, f"{dest.name}: a bibliography above {limit} bytes")
    dest.target()
    claims = [Claim.of(item) for item in parse(data.decode(errors="replace"))]
    verdict = resolve(mount.resolver.api, claims, mount.store.state.canonical)
    if verdict.problems:
        raise FsError(EINVAL, "; ".join(verdict.problems))
    keep(mount.layout, verdict.records)
    return mount.store.commit(partial(admit, dest=dest, papers=verdict.ids))
