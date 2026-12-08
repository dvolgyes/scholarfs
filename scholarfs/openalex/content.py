"""The PDFs that the OpenAlex content API keeps."""

import re
from dataclasses import dataclass, field

import httpx2

from scholarfs.net.api import Api
from scholarfs.net.reply import Reply

DOOR = "https://content.openalex.org"
WORK = re.compile(r"https://openalex\.org/(W\d{1,12})")


@dataclass(frozen=True)
class Content:
    """Finds the kept PDF of a work, and authorizes its download.

    One download costs credits of the key's daily budget; a lookup, a
    refusal and a missing file cost none.

    :ivar api: The works API client; it sends the key.
    :ivar grant: The ``Authorization`` value that only ``door`` receives.
    :ivar door: The scheme, host and port of the content API.
    """

    api: Api
    grant: str = field(repr=False)
    door: str = DOOR

    def locate(self, record: str) -> str | None:
        """Return the PDF URL of the work at ``record``; ``None`` without one.

        The ``FsError`` of the works API passes through: ``EIO`` when it
        does not answer, ``EACCES`` when it refuses the key.

        Args:
            record: The URL of the work in the works API.

        Returns:
            The content API URL of the PDF, which holds no key.
        """
        reply = self.api.call(
            "GET",
            record.removeprefix(self.api.base),
            params={"select": "id,has_content"},
        )
        match reply:
            case Reply(
                status=200, data={"id": str() as work, "has_content": {"pdf": True}}
            ) if found := WORK.fullmatch(work):
                return f"{self.door}/works/{found[1]}.pdf"
        return None

    def serves(self, url: httpx2.URL) -> bool:
        """Return whether ``url`` lies at ``door``, so it may carry ``grant``."""
        door = httpx2.URL(self.door)
        return (url.scheme, url.host, url.port) == (door.scheme, door.host, door.port)
