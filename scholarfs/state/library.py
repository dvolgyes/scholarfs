"""The library state and the changes it accepts."""

from dataclasses import dataclass, field

from scholarfs.state.change import Action, Change
from scholarfs.state.collection import Collection
from scholarfs.state.label import TRAINING, Label


@dataclass
class Library:
    """The content of ``library.json``.

    Each change method raises ``ValueError`` when the change does not fit
    the state; the state is then unchanged.

    :ivar revision: The revision of the last committed gesture.
    :ivar last_event_id: The ID of the last committed event.
    :ivar collections: The collections by name.
    :ivar aliases: The canonical ID of each retired paper ID.
    :ivar extra: Keys that version 2 keeps but does not read, such as ``reading``.
    """

    revision: int = 0
    last_event_id: int = 0
    collections: dict[str, Collection] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)
    extra: dict[str, object] = field(default_factory=dict)

    def label(self, collection: str, paper: str) -> Label | None:
        """Return the label of a pair, or ``None`` when unclassified."""
        found = self.collections.get(collection)
        return None if found is None else found.papers.get(paper)

    def canonical(self, paper: str) -> str:
        """Return the canonical ID of ``paper``, following aliases."""
        seen = {paper}
        while self.aliases.get(paper, paper) not in seen:
            paper = self.aliases[paper]
            seen.add(paper)
        return paper

    def apply(self, change: Change) -> None:
        """Apply one change; commit and replay both use this.

        Args:
            change: The change.

        Raises:
            ValueError: When the action is unknown or a field is missing.
        """
        c = change
        match c.action:
            case Action.CREATE if c.collection:
                self.create(c.collection)
            case Action.RENAME if c.old and c.new:
                self.rename(c.old, c.new)
            case Action.REMOVE if c.collection:
                self.remove(c.collection)
            case Action.CLASSIFY if c.collection and c.paper:
                self.classify(
                    c.collection, c.paper, None if c.new is None else Label(c.new)
                )
            case Action.ALIAS if c.paper and c.new:
                self.alias(c.paper, c.new)
            case _:
                raise ValueError(f"cannot apply {change!r}")

    def collection(self, name: str) -> Collection:
        """Return the collection ``name``.

        Args:
            name: The collection name.

        Returns:
            The collection.

        Raises:
            ValueError: When it does not exist.
        """
        if name not in self.collections:
            raise ValueError(f"no collection {name!r}")
        return self.collections[name]

    def create(self, name: str) -> None:
        """Create an empty collection; refuse an existing name."""
        if name in self.collections:
            raise ValueError(f"collection {name!r} exists")
        self.collections[name] = Collection()

    def rename(self, old: str, new: str) -> None:
        """Rename a collection; refuse an existing new name."""
        found = self.collection(old)
        if new in self.collections:
            raise ValueError(f"collection {new!r} exists")
        del self.collections[old]
        self.collections[new] = found

    def remove(self, name: str) -> None:
        """Remove a collection that holds no label."""
        if self.collection(name).papers:
            raise ValueError(f"collection {name!r} holds labels")
        del self.collections[name]

    def classify(self, collection: str, paper: str, label: Label | None) -> None:
        """Set the label of a pair; ``None`` clears it."""
        found = self.collection(collection)
        old = found.papers.pop(paper, None)
        if label is not None:
            found.papers[paper] = label
        if {old, label} & TRAINING:
            found.sample_revision += 1

    def alias(self, old: str, new: str) -> None:
        """Retire ``old`` for ``new``, moving its labels; a label of ``new`` wins."""
        if old == new:
            raise ValueError(f"alias of {old!r} to itself")
        for found in self.collections.values():
            label = found.papers.pop(old, None)
            if label is not None:
                found.papers.setdefault(new, label)
                found.sample_revision += label in TRAINING
        self.aliases[old] = new
