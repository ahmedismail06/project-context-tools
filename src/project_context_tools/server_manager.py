"""Ensure codebase-memory-mcp binary is installed."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

_BINARY_NAME = "codebase-memory-mcp"
_INSTALL_URL = (
    "https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh"
)
_KNOWN_INSTALL_PATHS = [
    Path.home() / ".local" / "bin" / _BINARY_NAME,
    Path(f"/usr/local/bin/{_BINARY_NAME}"),
]


def is_installed() -> bool:
    if shutil.which(_BINARY_NAME) is not None:
        return True
    return any(p.exists() for p in _KNOWN_INSTALL_PATHS)


def binary_path() -> str:
    found = shutil.which(_BINARY_NAME)
    if found:
        return found
    for p in _KNOWN_INSTALL_PATHS:
        if p.exists():
            return str(p)
    raise FileNotFoundError(f"{_BINARY_NAME} binary not found")


def install_server() -> None:
    import click

    click.echo(f"{_BINARY_NAME} is not installed.")
    click.echo(f"Install command: curl -fsSL {_INSTALL_URL} | bash")
    click.confirm("Proceed with installation?", abort=True)
    result = subprocess.run(f'curl -fsSL "{_INSTALL_URL}" | bash', shell=True)
    if result.returncode != 0:
        click.echo("Installation failed.", err=True)
        sys.exit(1)
    click.echo(f"{_BINARY_NAME} installed.")


def ensure_installed() -> None:
    """Install codebase-memory-mcp if the binary is not found."""
    if not is_installed():
        install_server()
        if not is_installed():
            import click
            click.echo(
                f"Installation failed — '{_BINARY_NAME}' not found after install.",
                err=True,
            )
            sys.exit(1)
