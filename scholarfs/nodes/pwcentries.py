"""The entries of a PwC paper directory."""

from functools import partial

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.hftwin import hftwin
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwccontent import pwccontent
from scholarfs.nodes.pwcfiles import pwcfiles
from scholarfs.nodes.pwcmanifest import pwcmanifest
from scholarfs.nodes.pwcmatched import pwcmatched
from scholarfs.nodes.pwcnear import pwcnear
from scholarfs.nodes.pwcrecord import pwcrecord
from scholarfs.nodes.pwcscores import pwcscores
from scholarfs.nodes.pwctags import pwctags
from scholarfs.nodes.equipped import equipped


def pwcentries(mount: Mount, key: str) -> dict[str, Child]:
    """Return the files and directories of the PwC paper ``key``.

    The record files come from the cached record. Evaluations, content,
    lineage, related papers and the S2 match send their requests only when
    opened or listed.
    """
    record = pwcrecord(mount, key)
    paper = record.data["paper"]
    matches = equipped(mount).matches
    return {
        **pwcfiles(record),
        **pwcscores(mount, key),
        f"pwc-{key}-content.md": Blob(make=partial(pwccontent, mount, key)),
        f"pwc-{key}-match.json": Blob(
            make=lambda: dump(matches.pwc(key) or {"pwc": key, "state": "unchecked"})
        ),
        f"pwc-{key}-manifest.json": Blob(make=lambda: dump(pwcmanifest(mount, key))),
        "tasks": pwctags(mount, "tasks", paper.get("tasks")),
        "methods": pwctags(mount, "methods", paper.get("methods")),
        **pwcnear(mount, key),
        "semantic_scholar": Folder(partial(pwcmatched, mount, key)),
        **hftwin(mount, paper.get("arxiv_id")),
    }
