"""MCP tools wrapping ansible / ansible-playbook.

Playbooks may live in this GitOps repo (public healthcheck) or in a local
host-ops tree (LAB_TOOLS_ROOT). Inventory for ping/list_hosts comes from
the host-ops tree when that env is set, otherwise from this repo.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

CLUSTER_ROOT = Path(
    os.environ.get(
        "PI_OPS_CLUSTER_ROOT",
        str(Path(__file__).resolve().parents[3]),
    )
).resolve()
LAB_ROOT = Path(
    os.environ.get("LAB_TOOLS_ROOT", "/home/dimi/Documents/Projects/lab-tools")
).resolve()
TIMEOUT = 180
DEFAULT_PLAYBOOK = "ansible/site.yml"


def _roots() -> list[Path]:
    roots = [CLUSTER_ROOT]
    if LAB_ROOT.exists() and LAB_ROOT not in roots:
        roots.append(LAB_ROOT)
    return roots


def _inventory_root() -> Path:
    if (LAB_ROOT / "ansible.cfg").is_file():
        return LAB_ROOT
    return CLUSTER_ROOT


def create_server() -> MCPServer:
    server = MCPServer(
        "lab-ansible",
        instructions=(
            "Ansible MCP for this lab. playbook_run defaults to check mode; "
            "set check=false only when the user asked to apply. "
            "Public healthcheck playbook is site.yml in this GitOps repo. "
            "Host-ops playbooks (sudoers, NTP, node_exporter) live in LAB_TOOLS_ROOT."
        ),
        version="0.1.0",
        log_level="WARNING",
    )
    register_tools(server)
    return server


def register_tools(server: MCPServer) -> None:
    @server.tool()
    def ping(limit: str = "all") -> str:
        """Ping inventory hosts. limit is an Ansible pattern such as k3s or pi_zero."""
        return _run(["ansible", limit, "-m", "ping"], cwd=_inventory_root())

    @server.tool()
    def list_hosts() -> str:
        """Show inventory hosts grouped as Ansible sees them."""
        return _run(["ansible-inventory", "--graph"], cwd=_inventory_root())

    @server.tool()
    def syntax_check(playbook: str = DEFAULT_PLAYBOOK) -> str:
        """ansible-playbook --syntax-check on an allowed playbook."""
        path, root = _playbook(playbook)
        return _run(["ansible-playbook", str(path), "--syntax-check"], cwd=root)

    @server.tool()
    def playbook_run(
        playbook: str = DEFAULT_PLAYBOOK,
        check: bool = True,
        limit: str | None = None,
    ) -> str:
        """Run an allowed playbook. check=true is dry-run. limit is a host pattern."""
        path, root = _playbook(playbook)
        cmd = ["ansible-playbook", str(path)]
        if check:
            cmd.append("--check")
        if limit:
            cmd.extend(["--limit", limit])
        return _run(cmd, cwd=root)


def _playbook(playbook: str) -> tuple[Path, Path]:
    raw = Path(playbook)
    candidates = [raw] if raw.is_absolute() else [root / raw for root in _roots()]
    if not raw.is_absolute() and playbook == DEFAULT_PLAYBOOK:
        # Prefer host-ops site.yml when present; public healthcheck is site.yml at repo root.
        candidates = [
            LAB_ROOT / "ansible/site.yml",
            CLUSTER_ROOT / "site.yml",
            *candidates,
        ]
    for path in candidates:
        path = path.resolve()
        if path.suffix not in {".yml", ".yaml"} or not path.is_file():
            continue
        for root in _roots():
            try:
                path.relative_to(root)
            except ValueError:
                continue
            return path, root
    raise ToolError("Playbook must stay inside the GitOps repo or LAB_TOOLS_ROOT.")


def _run(cmd: list[str], cwd: Path) -> str:
    env = os.environ.copy()
    env["ANSIBLE_CONFIG"] = str(cwd / "ansible.cfg")
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ToolError(f"ansible binary missing: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"Timed out after {TIMEOUT}s: {' '.join(cmd)}") from exc
    out = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise ToolError(out.strip() or f"exit {proc.returncode}")
    return out.strip() or "ok"
