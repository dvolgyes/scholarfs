"""The table cells of one evaluation row."""

from types import MappingProxyType
from typing import Any

from scholarfs.pwc.scope import scope

LINKS = MappingProxyType(
    {"source": "source_url", "code": "code_url", "model": "hf_model_url"}
)


def cells(row: dict[str, Any]) -> list[str]:
    """Return model, task scope, metrics, best rank, protocol and links.

    A row without links says ``code unknown``; pipes are escaped.
    """
    metrics = (row.get("metrics") or {}).items()
    links = [f"[{name}](<{row[f]}>)" for name, f in LINKS.items() if row.get(f)]
    found = [
        row.get("model_name"),
        scope(row),
        ", ".join(f"{k}: {v}" for k, v in metrics),
        f"{row.get('best_rank')} ({row.get('best_metric')})",
        row.get("evaluation_protocol"),
        " ".join(links) or "code unknown",
    ]
    return [str(c or "").replace("|", "\\|") for c in found]
