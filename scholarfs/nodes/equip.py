"""The providers of a library."""

from scholarfs.hf.hub import Hub
from scholarfs.net.api import Api
from scholarfs.nodes.providers import Providers
from scholarfs.pdf.failures import Failures
from scholarfs.pwc.client import Client
from scholarfs.pwc.matches import Matches
from scholarfs.pwc.places import Places
from scholarfs.settings.model import Settings
from scholarfs.store.layout import Layout


def equip(
    layout: Layout, pwc: Client, settings: Settings, *, hub: Api | None = None
) -> Providers:
    """Return the providers whose caches live under ``data/providers/``.

    Args:
        layout: The paths under ``data/``.
        pwc: The MCP client.
        settings: The settings in effect.
        hub: The Hugging Face client; ``None`` leaves its root out.

    Returns:
        The providers.
    """
    root = layout.data / "providers"
    places = Places(root / "paperswithcode.co")
    return Providers(
        pwc,
        places,
        Matches(places.matches),
        Failures(settings.net.failure_ttl),
        None if hub is None else Hub(hub, root / "huggingface.co"),
    )
