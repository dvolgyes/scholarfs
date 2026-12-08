"""The clients and caches of the catalog providers of one mount."""

from dataclasses import dataclass

from scholarfs.hf.hub import Hub
from scholarfs.pdf.failures import Failures
from scholarfs.pwc.client import Client
from scholarfs.pwc.matches import Matches
from scholarfs.pwc.places import Places


@dataclass(frozen=True)
class Providers:
    """Papers with Code, Hugging Face and their caches.

    :ivar pwc: The MCP client.
    :ivar places: The cache paths under ``data/providers/paperswithcode.co/``.
    :ivar matches: The PwC-S2 match index.
    :ivar failures: Recent failed refreshes, answered without a request.
    :ivar hub: The Hugging Face client and cache; ``None`` leaves its root out.
    """

    pwc: Client
    places: Places
    matches: Matches
    failures: Failures
    hub: Hub | None = None
