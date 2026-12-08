"""All settings of a mount."""

import dataclasses
from dataclasses import dataclass, field

from scholarfs.settings.kernel import Kernel
from scholarfs.settings.limits import Limits
from scholarfs.settings.net import Net
from scholarfs.settings.recs import Recs
from scholarfs.settings.cache import Cache


@dataclass(frozen=True)
class Settings:
    """Everything a mount can tune; defaults without a change.

    :ivar net: Request bounds and the PDF policy.
    :ivar limits: Listing, snapshot, and import limits.
    :ivar recs: Recommendation timing and size.
    :ivar kernel: Kernel cache timeouts.
    :ivar cache: How long provider answers are kept.
    """

    net: Net = field(default_factory=Net)
    limits: Limits = field(default_factory=Limits)
    recs: Recs = field(default_factory=Recs)
    kernel: Kernel = field(default_factory=Kernel)
    cache: Cache = field(default_factory=Cache)

    def flat(self) -> dict[str, object]:
        """Return every value under its spec name; holds no secret."""
        out: dict[str, object] = {}
        for group in (self.net, self.limits, self.recs, self.kernel, self.cache):
            for name, value in dataclasses.asdict(group).items():
                out[name] = list(value) if isinstance(value, tuple) else value
        return out

    def problems(self) -> list[str]:
        """Return the reasons why these values cannot run a mount."""
        out = [
            f"{name} must be positive"
            for name, value in self.flat().items()
            if isinstance(value, int | float)
            and value <= 0
            and name != "negative_timeout"
        ]
        if self.kernel.negative_timeout < 0:
            out.append("negative_timeout must not be negative")
        if not 1 <= self.recs.recommendation_count <= 500:
            out.append("recommendation_count must be 1..500")
        if not 1 <= self.limits.page_size <= 1000:
            out.append("page_size must be 1..1000")
        return out
