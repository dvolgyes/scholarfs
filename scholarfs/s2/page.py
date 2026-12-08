"""One page of an offset-paged Graph API list."""

from dataclasses import dataclass
from typing import Any

from scholarfs.net.reply import Reply


@dataclass(frozen=True)
class Page:
    """The items of one page and where the next one starts.

    :ivar items: The objects of the page, in provider order.
    :ivar next: The offset of the next page; ``None`` after the last.
    :ivar total: The total that the provider reports, if any.
    """

    items: list[dict[str, Any]]
    next: int | None = None
    total: int | None = None

    @classmethod
    def read(cls, reply: Reply) -> "Page":
        """Return the page in a 200 reply; see ``Reply.items`` for errors."""
        items = reply.items()
        body = reply.data if isinstance(reply.data, dict) else {}
        after = body.get("next")
        total = body.get("total")
        return cls(
            items,
            after if isinstance(after, int) else None,
            int(total)
            if isinstance(total, int | str) and str(total).isdecimal()
            else None,
        )
