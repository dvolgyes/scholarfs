"""The dispatch of one background job by its kind."""

from scholarfs.jobs.detail import detail
from scholarfs.jobs.follow import follow
from scholarfs.jobs.fulltext import fulltext
from scholarfs.jobs import kinds
from scholarfs.nodes.mount import Mount


def execute(mount: Mount, name: str) -> None:
    """Run the job ``<kind>:<paper id>``.

    Args:
        mount: The mount.
        name: The job.

    Raises:
        ValueError: For a kind that no job has.
    """
    kind, _, key = name.partition(":")
    match kind:
        case kinds.DETAIL:
            detail(mount, key)
        case kinds.FULLTEXT:
            fulltext(mount, key)
        case kinds.REFERENCES:
            follow(mount, key)
        case _:
            raise ValueError(f"no job of kind {kind!r}")
