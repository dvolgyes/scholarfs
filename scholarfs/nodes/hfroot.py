"""The ``huggingface.co/`` root."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.hffind import hffind
from scholarfs.nodes.hflisted import hflisted
from scholarfs.nodes.mount import Mount


def hfroot(mount: Mount) -> Folder:
    """Return the Hugging Face root: the cached papers listed, any arXiv ID by name."""
    papers = Folder(partial(hflisted, mount), find=partial(hffind, mount))
    return Folder(lambda: {"papers": papers})
