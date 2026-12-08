"""Which addresses a PDF fetch may connect to (D18)."""

from ipaddress import IPv4Address, IPv6Address, IPv6Network

NAT64 = IPv6Network("64:ff9b::/96")
LOW = 0xFFFFFFFF

type Ip = IPv4Address | IPv6Address


def public(ip: Ip) -> bool:
    """Return whether ``ip`` is a global unicast address.

    An IPv6 address that carries an IPv4 address (mapped, 6to4 or NAT64)
    is public only when that IPv4 address is: ``64:ff9b::a00:1`` reaches
    ``10.0.0.1`` through a NAT64 gateway.
    """
    if isinstance(ip, IPv6Address):
        inner = ip.ipv4_mapped or ip.sixtofour
        if inner is None and ip in NAT64:
            inner = IPv4Address(int(ip) & LOW)
        if inner is not None and not public(inner):
            return False
    return ip.is_global and not ip.is_multicast
