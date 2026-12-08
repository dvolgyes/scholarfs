"""The minimal entry of a paper whose metadata is pending."""


def stub(key: str) -> str:
    """Return a ``@misc`` entry that holds only the S2 paper ID."""
    return f"@misc{{{key},\n  s2paperid = {{{key}}},\n}}\n"
