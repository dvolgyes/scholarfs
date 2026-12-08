"""The Hugging Face client of one mount and its cache."""

from dataclasses import dataclass
from pathlib import Path

from scholarfs.hf.encoded import encoded
from scholarfs.net.api import Api
from scholarfs.refs.arxiv import arxiv


@dataclass(frozen=True)
class Hub:
    """The Hub API and the observations under ``data/providers/huggingface.co/``.

    :ivar api: The Hub client.
    :ivar root: That directory.
    """

    api: Api
    root: Path

    @property
    def papers(self) -> Path:
        """The cached paper observations, one directory each."""
        return self.root / "papers"

    def paper(self, base: str) -> Path:
        """Return the cache directory of the arXiv ID ``base``.

        Args:
            base: An arXiv ID without a version.

        Returns:
            ``papers/<encoded ID>``.

        Raises:
            ValueError: When ``base`` is not such an ID; provider data must
                not leave its directory.
        """
        if arxiv(base) != base:
            raise ValueError(f"not an arXiv ID: {base!r}")
        return self.papers / encoded(base)
