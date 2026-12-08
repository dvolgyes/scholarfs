"""The lasting PDF failure that keeps a remote-only PDF out of a listing."""

from datetime import timedelta
from typing import Any

from scholarfs.nodes.mount import Mount
from scholarfs.stamp import stamp
from scholarfs.store.manifest import manifest


def withheld(mount: Mount, key: str, url: str) -> dict[str, Any] | None:
    """Return the manifest entry of a PDF of ``key`` at ``url`` that is withheld.

    A download that ended ``unavailable`` withholds the PDF until
    ``pdf_retry`` has passed since the attempt; a new URL lifts it at once.
    Attempt times are UTC stamps of one fixed width, so they compare as text.
    """
    last = manifest(mount.layout, key)["assets"].get(f"{key}.pdf") or {}
    if last.get("state") != "unavailable" or last.get("source") != url:
        return None
    retry = timedelta(seconds=mount.settings.net.pdf_retry)
    since = stamp(mount.store.clock() - retry)
    return last if str(last.get("attempted_at")) > since else None
