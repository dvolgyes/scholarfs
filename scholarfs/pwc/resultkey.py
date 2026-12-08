"""The stable key of one leaderboard row."""

import hashlib
import json
from typing import Any

from scholarfs.pwc.patterns import PWC_ID

EVIDENCE = (
    "paper_id",
    "model_name",
    "harness",
    "split",
    "shots",
    "evaluation_protocol",
)


def resultkey(row: dict[str, Any], dataset: str) -> str:
    """Return the evaluation ID, or ``local-<digest>`` of the identifying evidence.

    The digest covers the dataset, the task scope, the paper, the model,
    the harness, the split, the shots and the protocol.
    """
    key = str(row.get("id"))
    if PWC_ID.fullmatch(key):
        return key
    tasks = sorted(str(s.get("task_id")) for s in row.get("rank_scopes") or [])
    evidence = [dataset, tasks, *(row.get(k) for k in EVIDENCE)]
    text = json.dumps(evidence, sort_keys=True, default=str)
    return "local-" + hashlib.sha256(text.encode()).hexdigest()[:12]
