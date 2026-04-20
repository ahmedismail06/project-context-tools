"""Merge graph facts + docs, call Claude, write output files."""

from __future__ import annotations

import sys
from pathlib import Path

import anthropic

from .config import ComponentConfig, ProjectConfig
from .doc_loader import load_doc_file, load_extra_facts
from .mcp_client import GraphFacts, McpConnectionError, fetch_graph_facts
from .templates import (
    MAIN_BRIEF_TEMPLATE,
    SUBAGENT_BRIEF_TEMPLATE,
    SYSTEM_PROMPT,
    USER_PROMPT_TEMPLATE,
)

_DELIMITER = "---SUBAGENT---"
_MODEL = "claude-sonnet-4-6"


def generate_brief(
    component_name: str,
    comp_config: ComponentConfig,
    project_config: ProjectConfig,
    *,
    anthropic_client: anthropic.Anthropic | None = None,
    graph_facts: GraphFacts | None = None,
    mcp_project: str | None = None,
) -> tuple[Path, Path]:
    """Generate main and subagent briefs. Returns (main_path, subagent_path)."""

    # --- fetch graph facts ---
    if graph_facts is None:
        mcp = project_config.mcp_server
        try:
            graph_facts = fetch_graph_facts(
                entry_file=comp_config.entry_file,
                primary_class=component_name,
                component_name=component_name,
                project=mcp_project or project_config.project_name,
            )
        except McpConnectionError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)

    # --- load docs ---
    doc_content = load_doc_file(comp_config.doc_file)
    extra_facts = load_extra_facts(comp_config.extra_facts_dir)

    doc_section = doc_content if doc_content else "(no documentation found — brief based on graph facts only)"

    # --- build prompt ---
    user_prompt = USER_PROMPT_TEMPLATE.format(
        component_name=component_name,
        main_template=MAIN_BRIEF_TEMPLATE.format(name=component_name),
        subagent_template=SUBAGENT_BRIEF_TEMPLATE.format(name=component_name),
        symbols=graph_facts.symbols or "(none)",
        dependencies=graph_facts.dependencies or "(none)",
        call_graph=graph_facts.call_graph or "(none)",
        references=graph_facts.references or "(none)",
        file_summary=graph_facts.file_summary or "(none)",
        doc_content=doc_section,
        extra_facts=extra_facts or "(none)",
    )

    # --- call Claude ---
    client = anthropic_client or anthropic.Anthropic()
    try:
        message = client.messages.create(
            model=_MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
    except anthropic.APIError as exc:
        print(f"Anthropic API error: {exc}", file=sys.stderr)
        sys.exit(1)

    raw_output = message.content[0].text

    # --- split on delimiter ---
    if _DELIMITER not in raw_output:
        print(
            f"Warning: model response did not contain '{_DELIMITER}' delimiter. "
            "Writing full response as main brief; subagent brief will be empty.",
            file=sys.stderr,
        )
        main_text = raw_output
        subagent_text = f"## Component: {component_name}\n(subagent brief generation failed)"
    else:
        parts = raw_output.split(_DELIMITER, maxsplit=1)
        main_text = parts[0].strip()
        subagent_text = parts[1].strip()

    # --- write output files ---
    output_dir = Path(project_config.output_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    main_path = output_dir / f"{component_name}_brief.md"
    subagent_path = output_dir / f"{component_name}_subagent.md"

    main_path.write_text(main_text, encoding="utf-8")
    subagent_path.write_text(subagent_text, encoding="utf-8")

    return main_path, subagent_path
