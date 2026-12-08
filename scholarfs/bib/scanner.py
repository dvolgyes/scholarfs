"""A cursor over BibTeX text."""

import re
from errno import EINVAL
from types import MappingProxyType

from scholarfs.bib.item import Item
from scholarfs.errors import FsError

NAME = re.compile(r"[^\s\"#%'(),={}]+")
BARE = re.compile(r"[^\s,#})]+")
CLOSERS = MappingProxyType({"{": "}", "(": ")"})


class Scanner:
    """Reads BibTeX tokens from one position onwards, without recursion.

    :ivar text: The whole file.
    :ivar pos: The index of the next unread character.
    """

    text: str
    pos: int

    def __init__(self, text: str) -> None:
        """Start at the beginning of ``text``."""
        self.text = text
        self.pos = 0

    def where(self, reason: str) -> str:
        """Return ``reason`` prefixed with the line of the cursor."""
        line = self.text.count("\n", 0, self.pos) + 1
        return f"BibTeX line {line}: {reason}"

    def peek(self) -> str:
        """Skip whitespace and return the next character, or ``""`` at the end."""
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1
        return self.text[self.pos : self.pos + 1]

    def take(self, chars: str) -> str:
        """Consume the next character, which must be one of ``chars``.

        Args:
            chars: The accepted characters.

        Returns:
            The character.

        Raises:
            FsError: ``EINVAL`` when another character or the end follows.
        """
        char = self.peek()
        if not char or char not in chars:
            raise FsError(EINVAL, self.where(f"expected one of {chars!r}"))
        self.pos += 1
        return char

    def word(self, *, pattern: re.Pattern[str] = NAME) -> str:
        """Consume a token that matches ``pattern``.

        Args:
            pattern: The token form.

        Returns:
            The token.

        Raises:
            FsError: ``EINVAL`` when no token follows.
        """
        self.peek()
        found = pattern.match(self.text, self.pos)
        if found is None:
            raise FsError(EINVAL, self.where("expected a name"))
        self.pos = found.end()
        return found[0]

    def group(self, opener: str) -> str:
        """Consume a delimited group after ``opener``; return its inside.

        Braces nest inside both ``{...}`` and ``"..."``; a quote closes only
        at brace depth zero.

        Args:
            opener: The character just consumed: ``{``, ``(`` or ``"``.

        Returns:
            The text between the delimiters.

        Raises:
            FsError: ``EINVAL`` when the group does not close.
        """
        closer = CLOSERS.get(opener, opener)
        start = self.pos
        depth = 0
        for index in range(start, len(self.text)):
            char = self.text[index]
            if depth == 0 and char == closer:
                self.pos = index + 1
                return self.text[start:index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth < 0:
                    break
        raise FsError(EINVAL, self.where(f"unclosed {opener!r}"))

    def value(self) -> str:
        """Consume a field value: parts in braces, quotes or bare, joined by ``#``."""
        parts = []
        while True:
            char = self.peek()
            if char in {"{", '"'}:
                self.pos += 1
                parts.append(self.group(char))
            else:
                parts.append(self.word(pattern=BARE))
            if self.peek() != "#":
                return "".join(parts)
            self.pos += 1

    def item(self, kind: str, closer: str) -> Item:
        """Consume the key and fields of an entry up to ``closer``.

        Args:
            kind: The entry type, already read.
            closer: The character that ends the entry.

        Returns:
            The entry; the first of repeated fields wins, and whitespace
            runs in values become single spaces.
        """
        key = self.word()
        fields: dict[str, str] = {}
        while self.take("," + closer) == ",":
            if self.peek() == closer:
                self.pos += 1
                break
            name = self.word().lower()
            self.take("=")
            fields.setdefault(name, " ".join(self.value().split()))
        return Item(kind, key, MappingProxyType(fields))
