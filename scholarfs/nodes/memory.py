"""What one mount session holds in memory and loses at unmount."""

from dataclasses import dataclass

from scholarfs.nodes.memo import Memo
from scholarfs.search.searches import Searches


@dataclass(frozen=True)
class Memory:
    """The in-memory state of one mount session.

    :ivar searches: The query snapshots of this session.
    :ivar papers: The paper directories kept while their inputs are unchanged.
    """

    searches: Searches
    papers: Memo
