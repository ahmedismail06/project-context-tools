"""Load doc files and extra facts from the filesystem."""

from __future__ import annotations

import sys
from pathlib import Path


def load_doc_file(doc_file: str) -> str | None:
    path = Path(doc_file)
    if not path.exists():
        print(
            f"Warning: doc_file '{doc_file}' not found. "
            "Brief will be generated from graph facts only.",
            file=sys.stderr,
        )
        return None
    return path.read_text(encoding="utf-8")


def load_extra_facts(extra_facts_dir: str | None) -> str:
    if extra_facts_dir is None:
        return ""

    facts_path = Path(extra_facts_dir)
    if not facts_path.exists():
        return ""

    parts: list[str] = []
    for facts_file in sorted(facts_path.iterdir()):
        if facts_file.is_file() and facts_file.suffix in {".md", ".txt", ".yaml", ".yml"}:
            parts.append(f"### {facts_file.name}\n{facts_file.read_text(encoding='utf-8')}")

    return "\n\n".join(parts)
