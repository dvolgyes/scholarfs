"""Whether downloaded bytes are the PDF (D18)."""

from errno import EACCES, EIO

from scholarfs.pdf.spooled import Spooled


def verdict(body: Spooled, declared: int | None) -> tuple[int, str] | None:
    """Return the errno and reason why ``body`` is not the PDF; ``None`` when it is.

    A body that does not start with ``%PDF-`` is another document, such as
    a login page (``EACCES``). One that differs from its declared length or
    has no ``%%EOF`` near its end is incomplete (``EIO``).
    """
    if body.head != b"%PDF-":
        return EACCES, "the response is not a PDF"
    if declared is not None and declared != body.size:
        return EIO, f"received {body.size} of {declared} declared bytes"
    if b"%%EOF" not in body.tail:
        return EIO, "the PDF has no end-of-file marker"
    return None
