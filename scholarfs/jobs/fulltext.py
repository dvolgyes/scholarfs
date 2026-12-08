"""The ``fulltext`` job: the S2 full-document response and its Markdown."""

import dataclasses
from errno import EIO

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.jobs.missed import missed
from scholarfs.jobs.transcribe import transcribe
from scholarfs.nodes.mount import Mount
from scholarfs.s2.document import document
from scholarfs.stamp import stamp
from scholarfs.store.asset import Asset
from scholarfs.store.note import note
from scholarfs.store.save import SOURCE


def fulltext(mount: Mount, key: str) -> None:
    """Save the extracted text of ``key`` in ``source/`` and render it as Markdown.

    A 404 records the text as unavailable; it says nothing about the paper
    or its PDF. A failure, or a response without text, is recorded and
    raised. The notice of the response goes with both files.

    Args:
        mount: The mount.
        key: The canonical paper ID.

    Raises:
        FsError: ``EIO`` for a response without text; the errno of a failed
            request.
    """
    path = mount.layout.document(key)
    at = stamp(mount.store.clock())
    asset = Asset(
        "semantic-scholar", f"{SOURCE}{key}/full-document", at, "application/json"
    )
    try:
        response = document(mount.resolver.api, key, urgent=False)
    except FsError as exc:
        missed(mount, key, path, asset.failure("failed", exc.message))
        raise
    if response is None:
        missed(
            mount,
            key,
            path,
            asset.failure("unavailable", "S2 has no redistributable text"),
        )
        return
    text, notice = response.get("text"), response.get("disclaimer")
    if (
        not isinstance(text, str)
        or not text.strip()
        or not isinstance(notice, str | None)
    ):
        missed(mount, key, path, asset.failure("failed", "the response has no text"))
        raise FsError(EIO, "the full-document response has no text")
    data = dump(response)
    asset = dataclasses.replace(asset, notice=notice)
    with mount.locks[key]:
        replace(path, data)
        note(mount.layout, key, f"source/{path.name}", asset.record(data))
        transcribe(mount.layout, key, text, asset)
