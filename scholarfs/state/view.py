"""The directories that show one collection (D6)."""

from dataclasses import dataclass
from enum import StrEnum
from errno import EROFS
from types import MappingProxyType

from scholarfs.errors import FsError
from scholarfs.state.label import Label
from scholarfs.state.library import Library

Kind = StrEnum(
    "Kind",
    [
        ("POSITIVE", ""),
        ("NEGATIVE", "-negative-sample"),
        ("HIDDEN", "-hidden"),
        ("RECOMMENDATION", "-recommendation"),
    ],
)

LABELS = MappingProxyType(
    {
        Kind.POSITIVE: Label.POSITIVE,
        Kind.NEGATIVE: Label.NEGATIVE,
        Kind.HIDDEN: Label.HIDDEN,
    }
)


@dataclass(frozen=True)
class View:
    """A classification or recommendation directory under ``collections/``.

    :ivar collection: The collection it shows.
    :ivar kind: Which papers it shows; the value is the name suffix.
    """

    collection: str
    kind: Kind

    @classmethod
    def find(cls, name: str, state: Library) -> "View | None":
        """Return the view that the directory ``name`` shows, or ``None``.

        A collection name wins over a sibling reading of the same name.
        """
        if name in state.collections:
            return cls(name, Kind.POSITIVE)
        for kind in Kind:
            base = name.removesuffix(kind)
            if kind and base != name and base in state.collections:
                return cls(base, kind)
        return None

    @property
    def name(self) -> str:
        """Return the directory name."""
        return self.collection + self.kind

    @property
    def label(self) -> Label | None:
        """Return the label it shows; ``None`` for recommendations."""
        return LABELS.get(self.kind)

    def target(self) -> Label:
        """Return the label that a gesture into this view sets.

        Returns:
            The label.

        Raises:
            FsError: ``EROFS`` for recommendations, which are generated.
        """
        if self.label is None:
            raise FsError(EROFS, f"{self.name}: recommendations are generated")
        return self.label
