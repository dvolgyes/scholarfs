"""The ``detail`` job: the full S2 record and the snapshots of one paper."""

from errno import EIO

from loguru import logger

from scholarfs.errors import FsError
from scholarfs.jobs.missed import missed
from scholarfs.jobs.sourceless import sourceless
from scholarfs.jobs.wanted import wanted
from scholarfs.nodes.mount import Mount
from scholarfs.s2.papers import papers
from scholarfs.stamp import stamp
from scholarfs.state.change import Action, Change
from scholarfs.store.asset import Asset
from scholarfs.store.keep import keep
from scholarfs.store.save import SOURCE, save


def detail(mount: Mount, key: str) -> None:
    """Fetch the S2 record of ``key`` and save its metadata, abstract and BibTeX.

    The request waits for every filesystem request. A record under another
    ID retires ``key`` for that ID (D14) and queues the jobs of the new one.
    A paper that S2 does not know keeps its stub, and its manifest records
    it as unavailable; a failure is recorded too, then raised. A record
    without a PDF source records the PDF as unavailable.

    Args:
        mount: The mount.
        key: The canonical paper ID.

    Raises:
        FsError: ``EIO`` for a record without a valid ID; the errno of a
            failed request.
    """
    at = stamp(mount.store.clock())
    path = mount.layout.file(key, "-metadata.json")
    asset = Asset("semantic-scholar", SOURCE + key, at, "application/json")
    try:
        record = papers(mount.resolver.api, [key], urgent=False)[0]
    except FsError as exc:
        missed(mount, key, path, asset.failure("failed", exc.message))
        raise
    if record is None:
        logger.warning("S2 does not know {}; its stub stays", key)
        missed(
            mount,
            key,
            path,
            asset.failure("unavailable", "S2 does not know this paper"),
        )
        return
    kept = keep(mount.layout, [record])
    if not kept:
        missed(
            mount,
            key,
            path,
            asset.failure("failed", "the S2 record has no valid paperId"),
        )
        raise FsError(EIO, "the S2 record has no valid paperId")
    if kept[0] != key:
        mount.store.transact([Change(Action.ALIAS, paper=key, new=kept[0])])
        for name, found in mount.store.state.collections.items():
            if kept[0] in found.papers:
                mount.background.refresh.touch(name)
        mount.background.jobs.add(wanted(mount.layout, kept[0]))
        return
    with mount.locks[key]:
        save(mount.layout, record, at=at)
        sourceless(mount.layout, record, at)
