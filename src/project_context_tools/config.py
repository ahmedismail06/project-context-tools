"""Load and validate .context-config.yml."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class McpServerConfig:
    host: str
    port: int


@dataclass
class ComponentConfig:
    doc_file: str
    entry_file: str
    extra_facts_dir: str | None = None


@dataclass
class ProjectConfig:
    project_name: str
    output_path: str
    mcp_server: McpServerConfig
    components: dict[str, ComponentConfig]


_REQUIRED_TOP_LEVEL = {"project_name", "output_path", "mcp_server", "components"}
_REQUIRED_COMPONENT = {"doc_file", "entry_file"}
_REQUIRED_MCP = {"host", "port"}


def load_config(config_path: Path = Path(".context-config.yml")) -> ProjectConfig:
    if not config_path.exists():
        print(
            f"Error: '{config_path}' not found.\n"
            "Run `pct init` to scaffold a config file.",
            file=sys.stderr,
        )
        sys.exit(1)

    with config_path.open() as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        print(f"Error: '{config_path}' must be a YAML mapping.", file=sys.stderr)
        sys.exit(1)

    missing_top = _REQUIRED_TOP_LEVEL - raw.keys()
    if missing_top:
        print(
            f"Error: '{config_path}' is missing required fields: {sorted(missing_top)}",
            file=sys.stderr,
        )
        sys.exit(1)

    mcp_raw = raw["mcp_server"]
    missing_mcp = _REQUIRED_MCP - (mcp_raw.keys() if isinstance(mcp_raw, dict) else set())
    if missing_mcp:
        print(
            f"Error: 'mcp_server' block is missing required fields: {sorted(missing_mcp)}",
            file=sys.stderr,
        )
        sys.exit(1)

    mcp = McpServerConfig(host=str(mcp_raw["host"]), port=int(mcp_raw["port"]))

    components_raw = raw["components"]
    if not isinstance(components_raw, dict):
        print("Error: 'components' must be a YAML mapping.", file=sys.stderr)
        sys.exit(1)

    components: dict[str, ComponentConfig] = {}
    for name, comp_raw in components_raw.items():
        if not isinstance(comp_raw, dict):
            print(f"Error: component '{name}' must be a YAML mapping.", file=sys.stderr)
            sys.exit(1)
        missing_comp = _REQUIRED_COMPONENT - comp_raw.keys()
        if missing_comp:
            print(
                f"Error: component '{name}' is missing required fields: {sorted(missing_comp)}",
                file=sys.stderr,
            )
            sys.exit(1)
        components[name] = ComponentConfig(
            doc_file=comp_raw["doc_file"],
            entry_file=comp_raw["entry_file"],
            extra_facts_dir=comp_raw.get("extra_facts_dir"),
        )

    return ProjectConfig(
        project_name=raw["project_name"],
        output_path=raw["output_path"],
        mcp_server=mcp,
        components=components,
    )


def resolve_component(config: ProjectConfig, name: str) -> ComponentConfig:
    if name not in config.components:
        available = ", ".join(sorted(config.components.keys()))
        print(
            f"Error: component '{name}' not found in config.\n"
            f"Available components: {available}",
            file=sys.stderr,
        )
        sys.exit(1)
    return config.components[name]
