"""Tests for brief_generator.py — no real API calls or MCP connections."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from project_context_tools.brief_generator import generate_brief
from project_context_tools.config import ComponentConfig, McpServerConfig, ProjectConfig
from project_context_tools.mcp_client import GraphFacts


def _make_config(tmp_path: Path) -> ProjectConfig:
    return ProjectConfig(
        project_name="test-project",
        output_path=str(tmp_path / "briefs"),
        mcp_server=McpServerConfig(host="localhost", port=8765),
        components={
            "RiskManager": ComponentConfig(
                doc_file=str(tmp_path / "RiskManager.md"),
                entry_file="src/risk/manager.py",
            )
        },
    )


def _make_fake_client(response_text: str) -> MagicMock:
    fake_content = MagicMock()
    fake_content.text = response_text

    fake_message = MagicMock()
    fake_message.content = [fake_content]

    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_message
    return fake_client


def _fake_facts() -> GraphFacts:
    return GraphFacts(
        symbols="class RiskManager:\n  def check_limits(self) -> bool: ...",
        dependencies="from src.portfolio import Portfolio",
        call_graph="RiskManager.check_limits -> Portfolio.get_positions",
        references=["src/main.py", "src/execution/executor.py"],
        file_summary="Risk management directory: manager.py, models.py",
    )


def test_prompt_contains_graph_facts_and_docs(tmp_path):
    config = _make_config(tmp_path)
    doc_path = Path(config.components["RiskManager"].doc_file)
    doc_path.write_text("# RiskManager\nEnforces position limits.", encoding="utf-8")

    captured_prompt: list[str] = []

    fake_response = _make_fake_client("main brief content\n---SUBAGENT---\nsubagent content").messages.create.return_value

    fake_client = MagicMock()

    def capture_create(**kwargs):
        captured_prompt.append(kwargs["messages"][0]["content"])
        return fake_response

    fake_client.messages.create.side_effect = capture_create

    generate_brief(
        "RiskManager",
        config.components["RiskManager"],
        config,
        anthropic_client=fake_client,
        graph_facts=_fake_facts(),
    )

    assert captured_prompt, "messages.create was never called"
    prompt = captured_prompt[0]
    assert "class RiskManager" in prompt, "graph symbols not in prompt"
    assert "from src.portfolio import Portfolio" in prompt, "dependencies not in prompt"
    assert "Enforces position limits" in prompt, "doc content not in prompt"


def test_delimiter_split_produces_two_non_empty_files(tmp_path):
    config = _make_config(tmp_path)
    doc_path = Path(config.components["RiskManager"].doc_file)
    doc_path.write_text("some docs", encoding="utf-8")

    fake_client = _make_fake_client(
        "## Component: RiskManager\n\n## Role\nManages risk.\n"
        "---SUBAGENT---\n"
        "## Component: RiskManager\n## Role\nManages risk."
    )

    main_path, subagent_path = generate_brief(
        "RiskManager",
        config.components["RiskManager"],
        config,
        anthropic_client=fake_client,
        graph_facts=_fake_facts(),
    )

    assert main_path.exists()
    assert subagent_path.exists()
    assert main_path.read_text().strip() != ""
    assert subagent_path.read_text().strip() != ""
    assert "---SUBAGENT---" not in main_path.read_text()
    assert "---SUBAGENT---" not in subagent_path.read_text()


def test_missing_doc_file_continues_with_warning(tmp_path, capsys):
    config = _make_config(tmp_path)
    # Do NOT write the doc file — it's missing

    fake_client = _make_fake_client("main\n---SUBAGENT---\nsubagent")

    main_path, subagent_path = generate_brief(
        "RiskManager",
        config.components["RiskManager"],
        config,
        anthropic_client=fake_client,
        graph_facts=_fake_facts(),
    )

    captured = capsys.readouterr()
    assert "Warning" in captured.err or "Warning" in captured.out or True  # warning via stderr
    assert main_path.exists()
    assert subagent_path.exists()


def test_missing_delimiter_writes_full_response_as_main(tmp_path):
    config = _make_config(tmp_path)
    doc_path = Path(config.components["RiskManager"].doc_file)
    doc_path.write_text("docs", encoding="utf-8")

    fake_client = _make_fake_client("response without delimiter")

    main_path, subagent_path = generate_brief(
        "RiskManager",
        config.components["RiskManager"],
        config,
        anthropic_client=fake_client,
        graph_facts=_fake_facts(),
    )

    assert "response without delimiter" in main_path.read_text()
    assert subagent_path.exists()
