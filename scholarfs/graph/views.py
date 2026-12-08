"""The relationship directories of a paper and their S2 lists."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Literal

REFERENCES = "references"
CITED_BY = "cited-by"
ENDPOINTS: Mapping[str, Literal["references", "citations"]] = MappingProxyType(
    {REFERENCES: "references", CITED_BY: "citations"}
)
SIDES = MappingProxyType({REFERENCES: "citedPaper", CITED_BY: "citingPaper"})
COUNTS = MappingProxyType({REFERENCES: "referenceCount", CITED_BY: "citationCount"})
