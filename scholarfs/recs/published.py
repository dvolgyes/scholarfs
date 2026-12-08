"""The cached recommendation result of one collection."""

import json

from loguru import logger

from scholarfs.disk.isfile import isfile
from scholarfs.recs.result import Result
from scholarfs.store.layout import Layout


def published(layout: Layout, name: str) -> Result | None:
    """Return the last result of collection ``name``, or ``None`` without a usable one.

    The cache can be rebuilt, so a damaged file counts as absent.

    Args:
        layout: The library paths.
        name: The collection.

    Returns:
        The result, or ``None``.
    """
    path = layout.recommendations / f"{name}.json"
    if not isfile(path):
        return None
    try:
        return Result.parse(json.loads(path.read_bytes()))
    except (ValueError, KeyError, TypeError) as exc:
        logger.warning("ignored the damaged recommendations of {}: {}", name, exc)
        return None
