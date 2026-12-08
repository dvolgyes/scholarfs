"""The error of a final answer from a PDF host."""

from errno import EACCES, EIO, ENOENT


def refusal(status: int, host: str) -> tuple[int, str] | None:
    """Return the errno and reason of ``status``; ``None`` for 200.

    404 and 410 confirm that the URL is gone (``ENOENT``); 401 and 403
    refuse (``EACCES``); anything else fails (``EIO``).
    """
    match status:
        case 200:
            return None
        case 404 | 410:
            return ENOENT, f"{host}: HTTP {status}"
        case 401 | 403:
            return EACCES, f"{host}: HTTP {status}"
    return EIO, f"{host}: HTTP {status}"
