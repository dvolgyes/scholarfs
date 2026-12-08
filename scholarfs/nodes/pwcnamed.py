"""The lookup of a PwC task or method by name."""

from functools import partial

from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcentity import pwcentity
from scholarfs.nodes.pwctopic import pwctopic
from scholarfs.pwc.alias import alias
from scholarfs.pwc.feeds import KINDS
from scholarfs.pwc.patterns import PWC_ID, SLUG


def pwcnamed(mount: Mount, kind: str, name: str) -> Child | None:
    """Return the directory of ``<slug>`` or ``<slug>~<id>``; one request when not cached.

    A synonym that the catalog resolves to another slug is a link to that
    directory. A slug that the catalog lacks fails with ``ENOENT``.

    Args:
        mount: The mount.
        kind: ``tasks`` or ``methods``.
        name: The entry name.

    Returns:
        The entry; ``None`` for a malformed name or a wrong ``~<id>``.
    """
    slug, _, suffix = name.partition("~")
    if not SLUG.fullmatch(slug) or (suffix and not PWC_ID.fullmatch(suffix)):
        return None
    entity = pwcentity(mount, kind, slug).data[KINDS[kind]]
    canonical, key = str(entity.get("slug")), str(entity.get("id"))
    if suffix not in {"", key} or not SLUG.fullmatch(canonical):
        return None
    if canonical != slug:
        return Link(f"{mount.point}/paperswithcode.co/{kind}/{alias(canonical, key)}")
    return Folder(partial(pwctopic, mount, kind, slug))
