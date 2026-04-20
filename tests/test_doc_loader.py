"""Tests for doc_loader.py."""

from __future__ import annotations

from pathlib import Path

from project_context_tools.doc_loader import load_doc_file, load_extra_facts


def test_load_doc_file_returns_content(tmp_path):
    doc = tmp_path / "RiskManager.md"
    doc.write_text("# RiskManager\nHandles position limits.", encoding="utf-8")
    result = load_doc_file(str(doc))
    assert result == "# RiskManager\nHandles position limits."


def test_load_doc_file_missing_returns_none(tmp_path):
    result = load_doc_file(str(tmp_path / "nonexistent.md"))
    assert result is None


def test_load_extra_facts_loads_all_files(tmp_path):
    facts_dir = tmp_path / "facts"
    facts_dir.mkdir()
    (facts_dir / "a.md").write_text("fact A", encoding="utf-8")
    (facts_dir / "b.txt").write_text("fact B", encoding="utf-8")
    (facts_dir / "skip.py").write_text("should be skipped", encoding="utf-8")

    result = load_extra_facts(str(facts_dir))
    assert "fact A" in result
    assert "fact B" in result
    assert "should be skipped" not in result


def test_load_extra_facts_none_dir_returns_empty():
    result = load_extra_facts(None)
    assert result == ""


def test_load_extra_facts_missing_dir_returns_empty(tmp_path):
    result = load_extra_facts(str(tmp_path / "nonexistent_dir"))
    assert result == ""


def test_load_extra_facts_empty_dir_returns_empty(tmp_path):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    result = load_extra_facts(str(empty_dir))
    assert result == ""
