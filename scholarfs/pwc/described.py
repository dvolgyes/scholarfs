"""The description of a PwC task or method."""

from typing import Any


def described(entity: dict[str, Any], kind: str) -> str:
    """Return Markdown with the name, the description and its source."""
    rows = [
        f"# {entity.get('full_name') or entity.get('name') or entity.get('slug')}",
        "",
        str(entity.get("description") or "No description."),
        "",
        f"Source: Papers with Code MCP `get_{kind}`; "
        f"<https://paperswithcode.co/{kind}s/{entity.get('slug')}>.",
    ]
    return "\n".join(rows) + "\n"
