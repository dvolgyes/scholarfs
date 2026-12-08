"""Network and PDF settings."""

from dataclasses import dataclass
from enum import StrEnum

MIB = 1 << 20

PdfFetch = StrEnum(
    "PdfFetch", [("OPEN", "open"), ("POSITIVE", "positive"), ("NEVER", "never")]
)


@dataclass(frozen=True)
class Net:
    """Request bounds and the PDF policy (O1); times are seconds.

    :ivar pdf_fetch: When a remote-only PDF is listed and fetched.
    :ivar pdf_max_bytes: The largest PDF accepted.
    :ivar pdf_timeout: The longest PDF download.
    :ivar request_timeout: The longest wait of a callback for a provider.
    :ivar failure_ttl: How long a failure answers at once before a retry.
    :ivar pdf_retry: How long a PDF that failed for good stays withheld.
    """

    pdf_fetch: PdfFetch = PdfFetch.OPEN
    pdf_max_bytes: int = 256 * MIB
    pdf_timeout: float = 120.0
    request_timeout: float = 30.0
    failure_ttl: float = 60.0
    pdf_retry: float = 7 * 86400.0
