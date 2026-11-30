"""Entry point for `lab-ansible`."""

from __future__ import annotations

import argparse
import os

DEFAULT_HTTP_HOST = os.environ.get("LAB_ANSIBLE_MCP_HOST", "127.0.0.1")
DEFAULT_HTTP_PORT = int(os.environ.get("LAB_ANSIBLE_MCP_PORT", "8756"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ansible MCP server (lab-ansible).")
    parser.add_argument(
        "--transport",
        choices=("stdio", "streamable-http"),
        default="stdio",
        help="stdio for a local MCP client; streamable-http for remote agents.",
    )
    parser.add_argument(
        "--host",
        default=DEFAULT_HTTP_HOST,
        help="Bind address for streamable-http (default 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_HTTP_PORT,
        help="TCP port for streamable-http (default 8756).",
    )
    args = parser.parse_args()

    from lab_ansible_mcp.server import create_server

    server = create_server()
    if args.transport == "stdio":
        server.run(transport="stdio")
        return
    server.run(
        transport="streamable-http",
        host=args.host,
        port=args.port,
        streamable_http_path="/mcp",
    )
