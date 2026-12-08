"""Whether a kept PwC tool result is a listing or the record of one item."""

DETAILS = frozenset(
    {"get_paper_info", "read_paper", "get_paper_evaluations", "get_task", "get_method"}
)


def listing(parts: object) -> bool:
    """Return whether the tool call that ``parts`` describe gives a listing.

    The record, text and scores of one paper and the record of one task or
    method are not listings; every other tool, an unknown one included, is.
    """
    match parts:
        case ["pwc", str() as tool, *_]:
            return tool not in DETAILS
    return True
