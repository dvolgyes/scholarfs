"""The root of the mount."""

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.collections import collections
from scholarfs.nodes.control import control
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.guide import guide
from scholarfs.nodes.hfroot import hfroot
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcroot import pwcroot
from scholarfs.nodes.queries import queries
from scholarfs.search.query import ROOTS


def top(mount: Mount) -> Folder:
    """Return the root directory; the provider roots need providers."""
    catalogs = {} if mount.providers is None else {"paperswithcode.co": pwcroot(mount)}
    if mount.providers is not None and mount.providers.hub is not None:
        catalogs["huggingface.co"] = hfroot(mount)
    return Folder(
        lambda: (
            catalogs
            | {
                "llms.txt": Blob(guide(mount.settings).encode()),
                ".paperfs": control(mount),
                "papers": Folder(),
                "paperid": Folder(),
                "authors": Folder(),
                "collections": collections(mount),
                **{root: queries(mount, root) for root in ROOTS},
            }
        )
    )
