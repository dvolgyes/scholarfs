"""The non-code resources of a PwC record, each kind apart."""

from typing import Any

KINDS = ("project_pages", "hf_models", "hf_datasets", "hf_spaces", "x_threads")


def resources(paper: dict[str, Any]) -> dict[str, Any]:
    """Return the project pages, HF resources and announcement posts by kind."""
    return {kind: paper.get(kind) or [] for kind in KINDS} | {
        "source": "mcp:get_paper_info(include_resources=true)"
    }
