"""One file record of a paper manifest."""

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Asset:
    """Where a managed file came from and what it holds.

    :ivar origin: The provider or ``user``.
    :ivar source: The source identifier or URL.
    :ivar at: The acquisition time.
    :ivar media: The media type.
    :ivar notice: The license or notice that the provider states, if any.
    """

    origin: str
    source: str
    at: str
    media: str
    notice: str | None = None

    def record(self, data: bytes) -> dict[str, object]:
        """Return the manifest record of ``data`` saved from this asset."""
        return {
            "origin": self.origin,
            "source": self.source,
            "acquired_at": self.at,
            "media_type": self.media,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "license": self.notice,
            "state": "ok",
            "reason": None,
            "attempted_at": self.at,
        }
