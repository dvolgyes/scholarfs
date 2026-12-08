"""The type of every node."""

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.link import Link

type Node = Folder | Blob | Disk | Link
