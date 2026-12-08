"""The JSON object of ``library.json``, schema 2."""

from scholarfs.state.library import Library

SCHEMA = 2


def encode(state: Library) -> dict[str, object]:
    """Return the ``library.json`` object of ``state``; kept keys come back unchanged.

    Args:
        state: The state.

    Returns:
        The object, with sorted collections, papers, and aliases.
    """
    return {
        **state.extra,
        "schema_version": SCHEMA,
        "revision": state.revision,
        "last_event_id": state.last_event_id,
        "collections": {
            name: {
                **c.extra,
                "sample_revision": c.sample_revision,
                "papers": {p: str(v) for p, v in sorted(c.papers.items())},
            }
            for name, c in sorted(state.collections.items())
        },
        "aliases": dict(sorted(state.aliases.items())),
    }
