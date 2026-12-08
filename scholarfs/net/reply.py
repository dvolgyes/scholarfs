"""A parsed JSON answer of a provider."""

import json
from dataclasses import dataclass
from errno import EIO
from typing import Any

from scholarfs.errors import FsError


@dataclass(frozen=True)
class Reply:
    """The status and JSON body of one response.

    :ivar status: The HTTP status.
    :ivar data: The parsed body; ``None`` when empty.
    """

    status: int
    data: object

    @classmethod
    def parse(cls, status: int, body: bytes) -> "Reply":
        """Return the reply for a body that must be JSON.

        Args:
            status: The HTTP status.
            body: The raw body.

        Returns:
            The reply.

        Raises:
            FsError: ``EIO`` when the body is not JSON.
        """
        try:
            return cls(status, json.loads(body) if body.strip() else None)
        except ValueError as exc:
            raise FsError(EIO, f"HTTP {status}: the body is not JSON") from exc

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
