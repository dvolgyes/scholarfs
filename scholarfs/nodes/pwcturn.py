"""The lookup of one page in the ``@page/`` of a PwC feed."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfeedpage import LAST, pwcfeedpage
from scholarfs.nodes.pwcpick import pwcpick
from scholarfs.nodes.turn import NUMBER


def pwcturn(
    mount: Mount, kind: str, slug: str | None, name: str, page: str
) -> Folder | None:
    """Return page ``page``, such as ``0002``, up to the provider's cap.

    It sends no request until it is used.
    """
    if not NUMBER.fullmatch(page) or not 1 <= int(page) <= LAST:
        return None
    entries = partial(pwcfeedpage, mount, kind, slug, name, int(page))
    return Folder(entries, find=partial(pwcpick, entries))
