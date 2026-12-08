"""The labels of one collection."""

from dataclasses import dataclass, field

from scholarfs.state.label import Label


@dataclass
class Collection:
    """The labels of one collection.

    :ivar sample_revision: Increases whenever the positive or negative set changes.
    :ivar papers: The label of each classified paper.
    :ivar extra: Keys that version 2 keeps but does not read, such as ``seen``.
    """

    sample_revision: int = 0
    papers: dict[str, Label] = field(default_factory=dict)
    extra: dict[str, object] = field(default_factory=dict)

    def ids(self, label: Label) -> list[str]:
        """Return the sorted IDs that carry ``label``."""
        return sorted(p for p, value in self.papers.items() if value is label)
