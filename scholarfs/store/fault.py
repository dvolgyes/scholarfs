"""Whether new bytes can become a selected document (D18)."""

from pathlib import Path

from scholarfs.pdf.spooled import Spooled
from scholarfs.pdf.verdict import verdict


def fault(final: Path, file: Path, body: Spooled) -> str | None:
    """Return why ``file`` cannot replace ``final``; ``None`` when it can.

    A PDF must start with ``%PDF-`` and end with ``%%EOF``; Markdown must be
    UTF-8 text.

    Args:
        final: The selected document, which names the kind.
        file: The new bytes.
        body: What ``measure`` read of ``file``.

    Returns:
        The reason, or ``None``.
    """
    if final.suffix == ".pdf":
        return None if verdict(body, None) is None else "is not a complete PDF"
    data = file.read_bytes()
    return (
        None if data.decode(errors="replace").encode() == data else "is not UTF-8 text"
    )
