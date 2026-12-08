"""Where the durable files of a library live (D2, D4)."""

from dataclasses import dataclass
from pathlib import Path

from scholarfs.names.entry import S2_ID


@dataclass(frozen=True)
class Layout:
    """The paths under one ``data/`` directory.

    :ivar data: The ``data/`` directory.
    """

    data: Path

    @property
    def papers(self) -> Path:
        """The physical paper directories."""
        return self.data / "papers"

    @property
    def graph(self) -> Path:
        """Fetched relationships, author records and paper stubs."""
        return self.data / "graph"

    @property
    def staging(self) -> Path:
        """Downloads and scratch files in flight."""
        return self.data / ".staging"

    @property
    def jobs(self) -> Path:
        """The background jobs that are queued or failed."""
        return self.data / "jobs.json"

    @property
    def recommendations(self) -> Path:
        """The last recommendation result of each collection."""
        return self.data / "cache" / "recommendations"

    def stub(self, key: str) -> Path:
        """Return the stub record file of a paper."""
        return self.graph / "papers" / f"{self.check(key)}.json"

    def edges(self, key: str, view: str) -> Path:
        """Return ``graph/<view>/<key>/``, which holds the saved pages of a list."""
        return self.graph / view / self.check(key)

    def file(self, key: str, suffix: str) -> Path:
        """Return ``papers/<key>/<key><suffix>``, such as ``-abstract.md``."""
        return self.papers / self.check(key) / f"{key}{suffix}"

    def document(self, key: str) -> Path:
        """Return ``papers/<key>/source/<key>-full-document.json``."""
        return self.papers / self.check(key) / "source" / f"{key}-full-document.json"

    @staticmethod
    def check(key: str) -> str:
        """Return ``key`` when it is a canonical S2 paper ID.

        A path built from provider data must not leave its directory.

        Args:
            key: The ID.

        Returns:
            The same ID.

        Raises:
            ValueError: When ``key`` is not 40 lower-case hex digits.
        """
        if not S2_ID.fullmatch(key):
            raise ValueError(f"not an S2 paper ID: {key!r}")
        return key
