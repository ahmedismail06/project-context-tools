"""Tests for config.py."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from project_context_tools.config import load_config, resolve_component


def _write_config(tmp_path: Path, content: str) -> Path:
    p = tmp_path / ".context-config.yml"
    p.write_text(textwrap.dedent(content))
    return p


VALID_YAML = """
    project_name: algo-trading
    output_path: briefs/
    mcp_server:
      host: localhost
      port: 8765
    components:
      RiskManager:
        doc_file: docs/RiskManager.md
        entry_file: src/risk/manager.py
      OrderExecutor:
        doc_file: docs/OrderExecutor.md
        entry_file: src/execution/executor.py
        extra_facts_dir: docs/facts/execution/
"""


def test_valid_config_loads(tmp_path):
    cfg_path = _write_config(tmp_path, VALID_YAML)
    config = load_config(cfg_path)

    assert config.project_name == "algo-trading"
    assert config.output_path == "briefs/"
    assert config.mcp_server.host == "localhost"
    assert config.mcp_server.port == 8765
    assert "RiskManager" in config.components
    assert "OrderExecutor" in config.components

    risk = config.components["RiskManager"]
    assert risk.doc_file == "docs/RiskManager.md"
    assert risk.entry_file == "src/risk/manager.py"
    assert risk.extra_facts_dir is None

    exec_ = config.components["OrderExecutor"]
    assert exec_.extra_facts_dir == "docs/facts/execution/"


def test_missing_config_file_exits(tmp_path):
    with pytest.raises(SystemExit):
        load_config(tmp_path / "nonexistent.yml")


def test_missing_top_level_field_exits(tmp_path):
    yaml_no_mcp = """
        project_name: test
        output_path: briefs/
        components:
          Foo:
            doc_file: docs/Foo.md
            entry_file: src/foo.py
    """
    cfg_path = _write_config(tmp_path, yaml_no_mcp)
    with pytest.raises(SystemExit):
        load_config(cfg_path)


def test_missing_component_field_exits(tmp_path):
    yaml_missing_entry = """
        project_name: test
        output_path: briefs/
        mcp_server:
          host: localhost
          port: 8765
        components:
          Foo:
            doc_file: docs/Foo.md
    """
    cfg_path = _write_config(tmp_path, yaml_missing_entry)
    with pytest.raises(SystemExit):
        load_config(cfg_path)


def test_unknown_component_exits(tmp_path):
    cfg_path = _write_config(tmp_path, VALID_YAML)
    config = load_config(cfg_path)
    with pytest.raises(SystemExit):
        resolve_component(config, "UnknownComponent")


def test_resolve_known_component(tmp_path):
    cfg_path = _write_config(tmp_path, VALID_YAML)
    config = load_config(cfg_path)
    comp = resolve_component(config, "RiskManager")
    assert comp.entry_file == "src/risk/manager.py"
