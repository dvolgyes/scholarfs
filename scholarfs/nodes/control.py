"""The ``.paperfs/`` node: settings, log, request counts and jobs."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount

HOST = "api.semanticscholar.org"


def control(mount: Mount) -> Folder:
    """Return ``.paperfs/``; the log, the counts and the jobs are read at open."""
    stats = mount.resolver.api.stats
    return Folder(
        lambda: {
            "config.json": Blob(dump(mount.settings.flat())),
            "log.jsonl": Blob(make=mount.journal.text),
            "stats.json": Blob(make=lambda: dump({"hosts": {HOST: dict(stats)}})),
            "jobs.json": Blob(make=lambda: dump(mount.background.jobs.rows())),
        }
    )
