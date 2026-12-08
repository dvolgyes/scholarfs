"""One parsed BibTeX entry."""

from dataclasses import dataclass, field
from types import MappingProxyType


@dataclass(frozen=True)
class Item:
    """An entry as the file states it.

    :ivar kind: The entry type in lower case, such as ``article``.
    :ivar key: The citation key.
    :ivar fields: Field values by lower-case name, outer delimiters removed.
    """

    kind: str
    key: str
    fields: MappingProxyType[str, str] = field(
        default_factory=lambda: MappingProxyType({})
    )
