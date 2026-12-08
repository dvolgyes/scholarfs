"""Canonical paper IDs of references, with at most one request each."""

import threading

from scholarfs.names.entry import S2_ID
from scholarfs.net.api import Api
from scholarfs.refs.present import present
from scholarfs.s2.papers import papers
from scholarfs.state.change import Action, Change
from scholarfs.state.store import Store
from scholarfs.store.keep import keep
from scholarfs.store.layout import Layout


class Resolver:
    """Resolves references in the forms of ``paperid/``.

    A canonical S2 ID that the library knows, or an external ID resolved
    earlier in this session, costs nothing. Any other reference costs one
    batch lookup; its record becomes a stub. An S2 ID that S2 answers with
    another ``paperId`` becomes an alias of it (D14).

    :ivar api: The S2 client.
    :ivar layout: The paths under ``data/``.
    :ivar store: The labels and aliases.
    :ivar lock: Guards ``memo``.
    :ivar memo: The S2 ID of each external ID resolved in this session.
    """

    api: Api
    layout: Layout
    store: Store
    lock: threading.Lock
    memo: dict[str, str]

    def __init__(self, api: Api, layout: Layout, store: Store) -> None:
        """Create a resolver with an empty memo.

        Args:
            api: The S2 client.
            layout: The paths under ``data/``.
            store: The labels and aliases.
        """
        self.api = api
        self.layout = layout
        self.store = store
        self.lock = threading.Lock()
        self.memo = {}

    def known(self, ref: str) -> str | None:
        """Return the canonical ID of ``ref`` without a request, or ``None``.

        Args:
            ref: A reference in the API form of ``refs.parse``.

        Returns:
            The ID, when the library knows the paper.
        """
        state = self.store.state
        if S2_ID.fullmatch(ref):
            found = state.canonical(ref)
            return found if present(self.layout, state, found) else None
        with self.lock:
            seen = self.memo.get(ref)
        return None if seen is None else state.canonical(seen)

    def find(self, ref: str) -> str | None:
        """Return the canonical ID of ``ref``, with one request when unknown.

        Args:
            ref: A reference in the API form of ``refs.parse``.

        Returns:
            The ID, or ``None`` when S2 does not know the paper.
        """
        if found := self.known(ref):
            return found
        record = papers(self.api, [ref])[0]
        kept = keep(self.layout, [record]) if record else []
        if not kept:
            return None
        if S2_ID.fullmatch(ref) and ref != kept[0]:
            self.store.transact([Change(Action.ALIAS, paper=ref, new=kept[0])])
        else:
            with self.lock:
                self.memo[ref] = kept[0]
        return self.store.state.canonical(kept[0])
