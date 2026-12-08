"""The network backend that enforces the address policy of a PDF fetch (D18)."""

import contextlib
from collections.abc import Callable, Iterable
from errno import EACCES, EIO
from typing import NoReturn

import httpcore2
from httpcore2 import NetworkBackend, NetworkStream, SyncBackend

from scholarfs.errors import FsError
from scholarfs.pdf.lookup import lookup
from scholarfs.pdf.public import Ip, public

type Option = (
    tuple[int, int, int]
    | tuple[int, int, bytes | bytearray]
    | tuple[int, int, None, int]
)


class Guarded(NetworkBackend):  # type: ignore[misc]
    """Connects only to addresses that the policy allows.

    The host is resolved here and every address is checked; the socket then
    goes to a checked address, so a second lookup cannot change the target.
    Every connection of the pool passes here, one per redirect host. TLS
    still verifies the certificate against the host name.

    :ivar inner: Opens the socket.
    :ivar allowed: Whether an address may be contacted.
    :ivar resolve: Returns the addresses of a host and port.
    """

    inner: NetworkBackend
    allowed: Callable[[Ip], bool]
    resolve: Callable[[str, int], list[Ip]]

    def __init__(
        self,
        inner: NetworkBackend | None = None,  # prr: noqa: PRR026
        *,
        allowed: Callable[[Ip], bool] = public,
        resolve: Callable[[str, int], list[Ip]] = lookup,
    ) -> None:
        """Bind the socket opener and the policy.

        Args:
            inner: Opens the socket; a plain ``SyncBackend`` by default.
            allowed: Whether an address may be contacted.
            resolve: Returns the addresses of a host and port.
        """
        self.inner = SyncBackend() if inner is None else inner
        self.allowed = allowed
        self.resolve = resolve

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,  # prr: noqa: PRR026
        local_address: str | None = None,  # prr: noqa: PRR026
        socket_options: Iterable[Option] | None = None,  # prr: noqa: PRR026
    ) -> NetworkStream:
        """Open a connection to a checked address of ``host``.

        Args:
            host: The host name or address literal of the URL.
            port: The port.
            timeout: The connect timeout.
            local_address: The source address.
            socket_options: Options for the socket.

        Returns:
            The stream to the first address that accepts; the error of the
            last address propagates.

        Raises:
            FsError: ``EACCES`` when any address is not allowed; ``EIO`` when
                the name does not resolve.
        """
        try:
            found = self.resolve(host, port)
        except OSError as exc:
            raise FsError(EIO, f"{host}: the name does not resolve") from exc
        refused = [ip for ip in found if not self.allowed(ip)]
        if refused or not found:
            shown = refused[0] if refused else "no address"
            raise FsError(EACCES, f"{host}: {shown} is not a public address")
        *others, last = found
        for ip in others:
            with contextlib.suppress(httpcore2.ConnectError, httpcore2.ConnectTimeout):
                return self.inner.connect_tcp(
                    str(ip), port, timeout, local_address, socket_options
                )
        return self.inner.connect_tcp(
            str(last), port, timeout, local_address, socket_options
        )

    def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,  # prr: noqa: PRR026
        socket_options: Iterable[Option] | None = None,  # prr: noqa: PRR026
    ) -> NoReturn:
        """Refuse a local socket: a PDF comes only from a public address.

        Args:
            path: The socket.
            timeout: Unused.
            socket_options: Unused.

        Raises:
            FsError: ``EACCES`` always.
        """
        del timeout, socket_options
        raise FsError(EACCES, f"{path}: a local socket is not a public address")
