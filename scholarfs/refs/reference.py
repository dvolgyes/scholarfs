"""The reference that a name gives: an entry ID or a reference form."""

from scholarfs.names.key import key
from scholarfs.refs.parse import parse


def reference(name: str) -> str | None:
    """Return the reference of ``name``, or ``None`` when it names no paper.

    An entry name gives its S2 paper ID; any other name must be a
    reference in the forms of ``paperid/``.
    """
    return key(name) or parse(name)
