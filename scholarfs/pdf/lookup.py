"""Name resolution for a PDF fetch."""

import socket
from ipaddress import ip_address

from scholarfs.pdf.public import Ip


def lookup(host: str, port: int) -> list[Ip]:
    """Return the distinct TCP addresses of ``host``, in resolver order.

    A name that does not resolve raises the ``OSError`` of the resolver.

    Args:
        host: The host name or address literal.
        port: The port.

    Returns:
        The addresses.
    """
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(dict.fromkeys(ip_address(info[4][0]) for info in infos))
