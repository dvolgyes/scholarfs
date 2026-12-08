"""A failed Papers with Code request and the stage that failed (D13)."""

from collections.abc import Mapping
from types import MappingProxyType

from scholarfs.errors import FsError


class PwcError(FsError):
    """A failure of the MCP client, with the facts that ``ranking.json`` records.

    :ivar detail: ``stage`` (``connect``, ``negotiate``, ``discovery`` or
        ``call``), ``method``, ``tool``, ``page``, ``status`` and the
        provider ``error`` code; an unknown fact is ``None``.
    """

    detail: Mapping[str, object]

    def __init__(self, code: int, message: str, detail: Mapping[str, object]) -> None:
        """Create the error.

        Args:
            code: The errno.
            message: The reason, for the error log.
            detail: The stage and the request facts.
        """
        super().__init__(code, message)
        self.detail = MappingProxyType(dict(detail))
