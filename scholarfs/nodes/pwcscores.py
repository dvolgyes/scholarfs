"""The evaluation files of a PwC paper, built at open."""

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcevaluations import pwcevaluations
from scholarfs.pwc.scores import scores
from scholarfs.pwc.stamped import stamped


def pwcscores(mount: Mount, key: str) -> dict[str, Blob]:
    """Return ``pwc-<key>-evaluations.json`` and ``.md``; they send requests at open."""
    return {
        f"pwc-{key}-evaluations.json": Blob(
            make=lambda: stamped(
                pwcevaluations(mount, key), "mcp:get_paper_evaluations"
            )
        ),
        f"pwc-{key}-evaluations.md": Blob(
            make=lambda: scores(pwcevaluations(mount, key).data).encode()
        ),
    }
