"""The bounds of the requests to one provider."""

from dataclasses import dataclass

from scholarfs.settings.net import MIB


@dataclass(frozen=True)
class Policy:
    """How long, how often, and how much one request may take.

    :ivar timeout: Seconds before a callback gives up (``request_timeout``).
    :ivar attempts: The most tries of one request.
    :ivar max_bytes: The largest decoded body accepted.
    :ivar base: The first backoff bound, in seconds; it doubles per retry.
    :ivar floor: The least pause after a 429, in seconds.
    """

    timeout: float = 30.0
    attempts: int = 5
    max_bytes: int = 64 * MIB
    base: float = 1.0
    floor: float = 1.0
