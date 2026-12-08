"""Where a retained version of a selected document is kept."""

from pathlib import Path

PREFIX = 16


def version(final: Path, digest: str) -> Path:
    """Return the file in ``versions/`` that keeps the bytes with SHA-256 ``digest``.

    ``<id>.pdf`` keeps ``<id>-<digest prefix>.pdf``, and ``<id>-content.md``
    keeps ``<id>-<digest prefix>-content.md``.
    """
    key = final.parent.name
    return (
        final.parent
        / "versions"
        / f"{key}-{digest[:PREFIX]}{final.name.removeprefix(key)}"
    )
