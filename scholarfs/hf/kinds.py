"""The kinds of Hub resources that cite a paper."""

from types import MappingProxyType

KINDS = MappingProxyType(
    {
        "models": ("model", "linkedModels", "numTotalModels", ""),
        "datasets": ("dataset", "linkedDatasets", "numTotalDatasets", "datasets/"),
        "spaces": ("space", "linkedSpaces", "numTotalSpaces", "spaces/"),
    }
)
