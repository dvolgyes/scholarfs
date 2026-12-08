"""The providers of a library."""

from scholarfs.nodes.providers import Providers
from scholarfs.pdf.failures import Failures
from scholarfs.pwc.client import Client
from scholarfs.pwc.matches import Matches
from scholarfs.pwc.places import Places
from scholarfs.settings.model import Settings
from scholarfs.store.layout import Layout


def equip(layout: Layout, pwc: Client, settings: Settings) -> Providers:
    """Return the providers whose caches live under ``data/providers/``."""
    places = Places(layout.data / "providers" / "paperswithcode.co")
    return Providers(
        pwc, places, Matches(places.matches), Failures(settings.net.failure_ttl)
    )
