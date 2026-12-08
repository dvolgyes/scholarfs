"""Which paper files the library owns."""

OPEN = ("-content.md", ".pdf")


def managed(key: str, name: str) -> bool:
    """Return whether ``name`` in the directory of ``key`` is a managed snapshot.

    Every name that begins with ``<key>.`` or ``<key>-`` is reserved; of
    those, the PDF and the content Markdown belong to the reader.
    """
    reserved = name.startswith((f"{key}.", f"{key}-"))
    return reserved and name.removeprefix(key) not in OPEN
