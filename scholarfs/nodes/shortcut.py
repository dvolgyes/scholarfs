"""An internet shortcut file for one URL."""


def shortcut(url: str) -> bytes:
    """Return an ``[InternetShortcut]`` file that opens ``url``.

    ``url`` must pass ``pdf.target``, which refuses control characters, so
    it stays on one line.
    """
    return f"[InternetShortcut]\nURL={url}\n".encode()
