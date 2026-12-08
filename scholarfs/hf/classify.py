"""What the Hub Markdown rendition of a paper holds."""

import re

SOURCE = re.compile(r"^URL Source: (\S+)$", re.MULTILINE)


def classify(text: str, base: str) -> dict[str, str | None]:
    """Return the class of the ``/papers/<base>.md`` text and the source it names.

    ``full_text`` needs a ``URL Source`` line that names the arXiv HTML of
    ``base``; ``page_only`` needs one that names the Hub paper page. Any
    other text is ``undetermined``.

    Args:
        text: The response text.
        base: The arXiv ID.

    Returns:
        ``classification``, ``url_source`` and ``edition``.
    """
    head = SOURCE.search(text[:2048])
    source = head[1] if head else None
    html = re.fullmatch(
        rf"https://arxiv\.org/html/{re.escape(base)}(v\d+)?", source or ""
    )
    if html:
        sort, edition = "full_text", html[1]
    elif source == f"https://huggingface.co/papers/{base}":
        sort, edition = "page_only", None
    else:
        sort, edition = "undetermined", None
    return {"classification": sort, "url_source": source, "edition": edition}
