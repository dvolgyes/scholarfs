"""The descriptive ``User-Agent`` of every request (D13)."""

from importlib.metadata import version

AGENT = f"scholarfs/{version('scholarfs')} (paper collections filesystem; httpx2)"
