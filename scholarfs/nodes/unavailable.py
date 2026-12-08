"""The note that explains a withheld PDF."""

from collections.abc import Mapping
from typing import Any


def unavailable(key: str, entry: Mapping[str, Any], retry: float) -> bytes:
    """Return ``<id>-pdf-unavailable.md`` for the manifest ``entry`` of the PDF.

    Args:
        key: The canonical paper ID.
        entry: The ``unavailable`` record of ``<id>.pdf``.
        retry: ``pdf_retry``, in seconds.

    Returns:
        The Markdown.
    """
    days = retry / 86400
    return (
        f"# The PDF of {key} is not available\n\n"
        f"- Reason: {entry.get('reason')}\n"
        f"- URL: <{entry.get('source')}>\n"
        f"- Origin: {entry.get('origin')}\n"
        f"- Attempted at: {entry.get('attempted_at')}\n\n"
        f"`{key}.pdf` is listed again {days:g} days after the attempt, "
        f"or at once when the paper record gives another URL.\n"
        f"`{key}.pdf.url` holds the URL for a browser.\n"
    ).encode()
