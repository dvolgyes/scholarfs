"""The labels of a collection and paper pair (D6)."""

from enum import StrEnum

Label = StrEnum(
    "Label", [("POSITIVE", "positive"), ("NEGATIVE", "negative"), ("HIDDEN", "hidden")]
)

TRAINING = frozenset({"positive", "negative"})
