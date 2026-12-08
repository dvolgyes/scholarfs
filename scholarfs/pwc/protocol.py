"""The MCP protocol constants of the Papers with Code client (D13)."""

from importlib.metadata import version
from types import MappingProxyType

BASE = "https://paperswithcode.co"
ENDPOINT = "/mcp"
VERSION = "2026-07-28"
SCHEMA = "v1"
META = MappingProxyType(
    {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientCapabilities": {},
        "io.modelcontextprotocol/clientInfo": {
            "name": "scholarfs",
            "version": version("scholarfs"),
        },
    }
)
STAGES = MappingProxyType(
    {"server/discover": "negotiate", "tools/list": "discovery", "tools/call": "call"}
)
