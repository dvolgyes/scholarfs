"""The run of one mount over an opened library."""

import os
import time
from pathlib import Path

import click

from scholarfs._vendor.mfusepy import fuse_invalidate_path
from scholarfs.commands.options import options
from scholarfs.fs.bridge import Bridge
from scholarfs.fs.session import Session
from scholarfs.hf.connect import connect as hubconnect
from scholarfs.net.policy import Policy
from scholarfs.net.shelves import shelves
from scholarfs.nodes.assemble import assemble
from scholarfs.openalex.connect import connect as oaconnect
from scholarfs.openalex.content import Content
from scholarfs.pwc.connect import connect as mcp
from scholarfs.s2.connect import connect
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store


def serve(
    store: Store,
    point: Path,
    *,
    key: str | None,
    openalex: str | None = None,
    foreground: bool,
) -> None:
    """Mount the library of ``store`` at ``point`` until it is unmounted.

    S2, OpenAlex and PwC answers are kept on disk: listings for
    ``list_cache_ttl``, records for ``detail_cache_ttl``; Hugging Face
    answers are not. With an
    OpenAlex key, a PDF that no other source gives comes from its content
    API.

    Args:
        store: The locked and recovered library.
        point: The resolved mountpoint.
        key: The S2 API key, or ``None``.
        openalex: The OpenAlex API key, or ``None``.
        foreground: Keep the mount in the terminal instead of detaching.

    Raises:
        click.ClickException: When libfuse refuses the mount.
    """
    settings = Settings()
    policy = Policy(timeout=settings.net.request_timeout)
    s2, pwc = shelves(store.root, settings.cache)
    api = connect(key, policy=policy, shelf=s2)
    ops = Session(
        assemble(
            store,
            api,
            settings,
            point=point,
            background=key is not None,
            pwc=mcp(policy=policy, shelf=pwc),
            hub=hubconnect(policy=policy),
            content=None
            if openalex is None
            else Content(
                oaconnect(openalex, policy=policy, shelf=s2),
                grant=f"Bearer {openalex}",
            ),
        ),
        owner=(os.getuid(), os.getgid()),
        mtime=time.time_ns(),
        invalidate=fuse_invalidate_path,
    )
    try:
        Bridge(ops, str(point), **options(settings.kernel, foreground=foreground))
    except RuntimeError as exc:
        raise click.ClickException(f"cannot mount at {point}: {exc}") from exc
