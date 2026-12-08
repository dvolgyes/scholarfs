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
        return self.entry(len(data), hashlib.sha256(data).hexdigest())

    def entry(self, size: int, digest: str) -> dict[str, object]:
        """Return the manifest record of ``size`` bytes with SHA-256 ``digest``."""
        return {
            "origin": self.origin,
            "source": self.source,
            "acquired_at": self.at,
            "media_type": self.media,
            "size_bytes": size,
            "sha256": digest,
            "license": self.notice,
            "state": "ok",
            "reason": None,
            "attempted_at": self.at,
        }

    def failure(self, state: str, reason: str) -> dict[str, object]:
        """Return the manifest record of an attempt that saved nothing.

        Args:
            state: ``failed``, retried later, or ``unavailable``, gone at the source.
            reason: Why.

        Returns:
            The record; ``at`` is the attempt time.
        """
        return self.entry(0, "") | {
            "acquired_at": None,
            "size_bytes": None,
            "sha256": None,
            "state": state,
            "reason": reason,
        }
