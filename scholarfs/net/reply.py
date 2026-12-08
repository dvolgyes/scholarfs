"""A parsed JSON answer of a provider."""

import json
from dataclasses import dataclass
from errno import EIO
from typing import Any

from scholarfs.errors import FsError


@dataclass(frozen=True)
class Reply:
    """The status and body of one response.

    :ivar status: The HTTP status.
    :ivar data: The parsed JSON body, or the text of a text reply;
        ``None`` for an empty JSON body.
    :ivar more: The URL of the ``rel="next"`` link, when the response has one.
    """

    status: int
    data: object
    more: str | None = None

    @classmethod
    def parse(cls, status: int, body: bytes, *, more: str | None = None) -> "Reply":
        """Return the reply for a body that must be JSON.

        Args:
            status: The HTTP status.
            body: The raw body.
            more: The next-page URL.

        Returns:
            The reply.

        Raises:
            FsError: ``EIO`` when the body is not JSON.
        """
        try:
            return cls(status, json.loads(body) if body.strip() else None, more)
        except ValueError as exc:
            raise FsError(EIO, f"HTTP {status}: the body is not JSON") from exc

    @classmethod
    def text(cls, status: int, body: bytes, *, more: str | None = None) -> "Reply":
        """Return the reply for a text body; invalid UTF-8 is replaced.

        Args:
            status: The HTTP status.
            body: The raw body.
            more: The next-page URL.

        Returns:
            The reply.
        """
        return cls(status, body.decode("utf-8", "replace"), more)

    def items(self, *, key: str = "data") -> list[dict[str, Any]]:
        """Return the objects in the list under ``key`` of a 200 reply.

        Args:
            key: The member that holds the list.

        Returns:
            The objects; other list members are skipped.

        Raises:
            FsError: ``EIO`` when the reply is not a 200 with that list.
        """
        match self.status, self.data:
            case 200, dict() as body if isinstance(body.get(key), list):
                return [x for x in body[key] if isinstance(x, dict)]
        raise FsError(EIO, f"HTTP {self.status}: no {key!r} list in the reply")
