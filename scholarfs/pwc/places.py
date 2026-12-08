"""Where the PwC observations of a library live."""

from dataclasses import dataclass
from pathlib import Path

from scholarfs.pwc.feeds import FEEDS, KINDS
from scholarfs.pwc.patterns import PWC_ID, SLUG


@dataclass(frozen=True)
class Places:
    """The paths under ``data/providers/paperswithcode.co/``.

    :ivar root: That directory.
    """

    root: Path

    @property
    def papers(self) -> Path:
        """The cached paper records, one directory each."""
        return self.root / "papers"

    @property
    def matches(self) -> Path:
        """The PwC-S2 match index."""
        return self.root / "matches.json"

    def paper(self, key: str) -> Path:
        """Return the cache directory of the PwC paper ``key``.

        Args:
            key: The PwC catalog ID.

        Returns:
            ``papers/<key>``.

        Raises:
            ValueError: When ``key`` is not a PwC catalog ID; provider data
                must not leave its directory.
        """
        if not PWC_ID.fullmatch(key):
            raise ValueError(f"not a PwC catalog ID: {key!r}")
        return self.papers / key

    def entity(self, kind: str, slug: str) -> Path:
        """Return the cache directory of the task or method ``slug``.

        Args:
            kind: ``tasks`` or ``methods``.
            slug: The entity slug.

        Returns:
            ``<kind>/<slug>``.

        Raises:
            ValueError: When ``kind`` or ``slug`` is not well formed.
        """
        if kind not in KINDS or not SLUG.fullmatch(slug):
            raise ValueError(f"not a PwC {kind} slug: {slug!r}")
        return self.root / kind / slug

    def index(self, kind: str) -> Path:
        """Return the cached first listing of ``kind``.

        Args:
            kind: ``tasks`` or ``methods``.

        Returns:
            ``<kind>/index.json``.

        Raises:
            ValueError: When ``kind`` is neither.
        """
        if kind not in KINDS:
            raise ValueError(f"not a PwC entity kind: {kind!r}")
        return self.root / kind / "index.json"

    def feed(self, kind: str, slug: str | None, name: str, number: int) -> Path:
        """Return the cached page ``number`` of a feed.

        Args:
            kind: ``tasks`` or ``methods``.
            slug: The named entity; ``None`` for the root feed.
            name: The feed name.
            number: The filesystem page, from 1.

        Returns:
            ``feeds/<kind>/<slug or @root>/<name>/<number:04d>.json``.

        Raises:
            ValueError: When a part is not well formed.
        """
        scope = "@root" if slug is None else self.entity(kind, slug).name
        if kind not in KINDS or name not in FEEDS or not 0 < number < 10_000:
            raise ValueError(f"not a PwC feed page: {kind}/{scope}/{name}/{number}")
        return self.root / "feeds" / kind / scope / name / f"{number:04d}.json"

    def board(self, task: str, dataset: str) -> Path:
        """Return the cached leaderboard pages of ``dataset`` under ``task``.

        Args:
            task: The task catalog ID.
            dataset: The dataset catalog ID.

        Returns:
            ``leaderboards/<task>/<dataset>/benchmark.json``.

        Raises:
            ValueError: When an ID is not well formed.
        """
        if not (PWC_ID.fullmatch(task) and PWC_ID.fullmatch(dataset)):
            raise ValueError(f"not a PwC leaderboard: {task}/{dataset}")
        return self.root / "leaderboards" / task / dataset / "benchmark.json"
