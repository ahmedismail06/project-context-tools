"""Click entry point for pct."""

from __future__ import annotations

import os
import stat
import sys
from datetime import datetime
from pathlib import Path

import click

from .brief_generator import generate_brief
from .config import load_config, resolve_component
from .mcp_client import McpConnectionError, derive_project_name, index_repository
from .server_manager import ensure_installed

_CONFIG_FILE = ".context-config.yml"
_HOOK_PATH = ".git/hooks/post-commit"

_CONFIG_TEMPLATE = """\
# project-context-tools configuration
# Run `pct brief --component <Name>` from this directory to generate briefs.

project_name: my-project          # human-readable project name
output_path: briefs/              # where generated briefs are written

mcp_server:
  host: localhost
  port: 8765                      # port where codebase-memory-mcp is listening

components:
  # Add one entry per component you want to brief.
  # ExampleComponent:
  #   doc_file: docs/ExampleComponent.md          # required: human-written docs
  #   entry_file: src/example/component.py        # required: primary source file
  #   extra_facts_dir: docs/facts/example/        # optional: directory of extra .md/.txt facts
"""

_GIT_HOOK_TEMPLATE = """\
#!/bin/sh
# Auto-update codebase-memory-mcp after each commit.
# Adjust the command below to match your codebase-memory-mcp installation.
codebase-memory-mcp --incremental || true
"""


@click.group()
def main() -> None:
    """project-context-tools (pct) — generate Claude Code codebase briefs."""


@main.command()
@click.option("--component", default=None, help="Component name to brief.")
@click.option("--all", "all_components", is_flag=True, help="Brief all components in config.")
def brief(component: str | None, all_components: bool) -> None:
    """Generate a brief for one or all components."""
    import os

    if not component and not all_components:
        click.echo("Error: provide --component <Name> or --all.", err=True)
        sys.exit(1)

    config = load_config()
    mcp = config.mcp_server

    # Ensure server is installed and running
    ensure_installed()

    # Index the current repository so the server has up-to-date facts
    repo_path = os.getcwd()
    mcp_project = derive_project_name(repo_path)
    click.echo(f"Indexing repository at {repo_path}...")
    try:
        index_repository(repo_path)
    except McpConnectionError as exc:
        click.echo(f"Error indexing repository: {exc}", err=True)
        sys.exit(1)

    targets: list[str]
    if all_components:
        targets = list(config.components.keys())
    else:
        resolve_component(config, component)  # exits on unknown name
        targets = [component]

    for name in targets:
        comp_config = config.components[name]
        click.echo(f"Generating brief for {name}...")
        main_path, subagent_path = generate_brief(name, comp_config, config, mcp_project=mcp_project)
        click.echo(f"  Written: {main_path}")
        click.echo(f"  Written: {subagent_path}")


@main.command("init")
@click.option("--force", is_flag=True, help="Overwrite existing config.")
def init_cmd(force: bool) -> None:
    """Scaffold .context-config.yml and install a git post-commit hook."""
    config_path = Path(_CONFIG_FILE)

    if config_path.exists() and not force:
        click.echo(
            f"'{_CONFIG_FILE}' already exists. Use --force to overwrite.", err=True
        )
        sys.exit(1)

    config_path.write_text(_CONFIG_TEMPLATE, encoding="utf-8")
    click.echo(f"Wrote {_CONFIG_FILE}")

    hook_path = Path(_HOOK_PATH)
    if hook_path.parent.exists():
        hook_path.write_text(_GIT_HOOK_TEMPLATE, encoding="utf-8")
        hook_path.chmod(hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        click.echo(f"Installed git hook at {_HOOK_PATH}")
    else:
        click.echo("Not a git repository — skipping git hook installation.")

    click.echo(
        "\nNext steps:\n"
        f"  1. Edit '{_CONFIG_FILE}' and fill in your components.\n"
        "  2. Start codebase-memory-mcp on the configured host:port.\n"
        "  3. Run `pct brief --component <Name>` to generate your first brief."
    )


@main.command()
def status() -> None:
    """Show config, MCP server reachability, and last brief timestamps."""
    config = load_config()
    click.echo(f"Project : {config.project_name}")
    click.echo(f"Output  : {config.output_path}")
    click.echo(f"MCP     : {config.mcp_server.host}:{config.mcp_server.port}")

    from .server_manager import is_installed
    mcp_status = "installed (stdio)" if is_installed() else "NOT INSTALLED — run `pct brief` to install"
    click.echo(f"MCP status: {mcp_status}")

    click.echo(f"\nComponents ({len(config.components)}):")
    output_dir = Path(config.output_path)
    for name in sorted(config.components.keys()):
        brief_path = output_dir / f"{name}_brief.md"
        if brief_path.exists():
            mtime = datetime.fromtimestamp(brief_path.stat().st_mtime).strftime(
                "%Y-%m-%d %H:%M"
            )
            last = f"last brief: {mtime}"
        else:
            last = "no brief yet"
        click.echo(f"  {name:30s} {last}")
