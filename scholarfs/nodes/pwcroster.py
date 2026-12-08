"""The listing of ``tasks/`` or ``methods/``."""

from functools import partial

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfeeds import pwcfeeds
from scholarfs.nodes.pwcmethodindex import pwcmethodindex
from scholarfs.nodes.pwcresolved import pwcresolved
from scholarfs.nodes.pwctaskindex import pwctaskindex


def pwcroster(mount: Mount, kind: str) -> dict[str, Child]:
    """Return the resolved entities, the seven root feeds and ``index.tsv``; it sends no request."""
    index = pwctaskindex if kind == "tasks" else pwcmethodindex
    return {
        **pwcresolved(mount, kind),
        **pwcfeeds(mount, kind, None),
        "index.tsv": Blob(make=partial(index, mount)),
    }
