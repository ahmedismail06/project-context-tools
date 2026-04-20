"""MCP server exposing pct brief generation as tools for Claude Code."""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .brief_generator import generate_brief
from .config import load_config, resolve_component
from .mcp_client import McpConnectionError, derive_project_name, index_repository
from .server_manager import ensure_installed

mcp = FastMCP("project-context-tools")


def _project_dir(project_dir: str | None) -> Path:
    return Path(project_dir).resolve() if project_dir else Path(os.getcwd()).resolve()


@mcp.tool()
def list_components(project_dir: str | None = None) -> str:
    """List all components defined in .context-config.yml and whether a brief exists."""
    cwd = _project_dir(project_dir)
    config = load_config(cwd / ".context-config.yml")
    output_dir = Path(config.output_path) if Path(config.output_path).is_absolute() else cwd / config.output_path
    lines = [f"Project: {config.project_name}", ""]
    for name in sorted(config.components.keys()):
        brief_path = output_dir / f"{name}_brief.md"
        status = "brief ready" if brief_path.exists() else "no brief yet"
        lines.append(f"  {name}: {status}")
    return "\n".join(lines)


@mcp.tool()
def get_brief(component_name: str, project_dir: str | None = None) -> str:
    """Return the brief for a component, generating it first if it doesn't exist yet."""
    cwd = _project_dir(project_dir)
    config = load_config(cwd / ".context-config.yml")
    resolve_component(config, component_name)

    output_dir = Path(config.output_path) if Path(config.output_path).is_absolute() else cwd / config.output_path
    brief_path = output_dir / f"{component_name}_brief.md"

    if brief_path.exists():
        return brief_path.read_text(encoding="utf-8")

    return _generate(component_name, cwd, config)


@mcp.tool()
def regenerate_brief(component_name: str, project_dir: str | None = None) -> str:
    """Force-regenerate the brief for a component and return the updated content."""
    cwd = _project_dir(project_dir)
    config = load_config(cwd / ".context-config.yml")
    resolve_component(config, component_name)
    return _generate(component_name, cwd, config)


def _generate(component_name: str, cwd: Path, config) -> str:
    ensure_installed()

    mcp_project = derive_project_name(str(cwd))
    try:
        index_repository(str(cwd))
    except McpConnectionError as exc:
        return f"Error indexing repository: {exc}"

    old_cwd = os.getcwd()
    try:
        os.chdir(cwd)
        comp_config = config.components[component_name]
        # Resolve output_path relative to project dir
        import dataclasses
        from .config import ProjectConfig
        resolved_config = dataclasses.replace(
            config,
            output_path=str(cwd / config.output_path) if not Path(config.output_path).is_absolute() else config.output_path,
        )
        main_path, _ = generate_brief(
            component_name,
            comp_config,
            resolved_config,
            mcp_project=mcp_project,
        )
        return main_path.read_text(encoding="utf-8")
    except McpConnectionError as exc:
        return f"Error generating brief: {exc}"
    finally:
        os.chdir(old_cwd)


def serve() -> None:
    mcp.run()
