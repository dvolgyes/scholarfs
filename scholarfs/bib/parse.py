"""All entries of a BibTeX file."""

from errno import EINVAL

from scholarfs.bib.item import Item
from scholarfs.bib.scanner import Scanner
from scholarfs.errors import FsError

IGNORED = frozenset({"comment", "preamble", "string"})


def parse(text: str) -> list[Item]:
    """Return the entries of ``text`` in file order.

    Text outside entries is a comment, as in BibTeX. ``@comment``,
    ``@preamble`` and ``@string`` are skipped; a macro name stays a bare
    value. The scan is iterative, so nesting depth costs no stack.

    Args:
        text: The file content; the caller bounds its size.

    Returns:
        The entries.

    Raises:
        FsError: ``EINVAL`` when the text is malformed or holds no entry.
    """
    scan = Scanner(text)
    items = []
    while (at := text.find("@", scan.pos)) >= 0:
        scan.pos = at + 1
        kind = scan.word().lower()
        opener = scan.take("{(")
        if kind in IGNORED:
            scan.group(opener)
        else:
            items.append(scan.item(kind, "}" if opener == "{" else ")"))
    if not items:
        raise FsError(EINVAL, "no BibTeX entry")
    return items
