"""Brief section definitions and prompt templates."""

SYSTEM_PROMPT = """\
You are a codebase brief writer. You will be given structural facts extracted from a code graph \
and human-written documentation about a software component. Synthesize both into a coherent brief \
that an AI coding assistant can orient from immediately. Rules: do not invent anything not present \
in the inputs. Prefer the project docs for intent and design decisions. Prefer the graph facts for \
accuracy about what exists. Be specific — name actual functions, files, and data flows. \
Do not use generic filler phrases.\
"""

MAIN_BRIEF_TEMPLATE = """\
## Component: {name}

## Role
2-3 sentences. What this component does and why it exists in the system.

## Key Files
Flat list. Path + one-line purpose for each.

## Public Interface
Exported classes and functions with their signatures and a one-line description.

## Internal Architecture
Major subsystems, data flow, how the pieces connect internally.

## Dependencies
Internal components this depends on. External packages that matter.

## Data Contracts
Schemas, types, message formats that cross the component boundary.

## Known Constraints / Gotchas
Anything likely to surprise an engineer working in this component.
"""

SUBAGENT_BRIEF_TEMPLATE = """\
## Component: {name}
## Role
## Key Files
## Public Interface
## Your Task
"""

USER_PROMPT_TEMPLATE = """\
Generate a brief for the component named "{component_name}" using the inputs below.

Output EXACTLY two documents separated by the delimiter `---SUBAGENT---` on its own line.

The first document must follow this structure:
{main_template}

The second document must follow this structure:
{subagent_template}

---
## Graph Facts

### Symbols
{symbols}

### Dependencies
{dependencies}

### Call Graph
{call_graph}

### References
{references}

### File Summary
{file_summary}

---
## Documentation
{doc_content}

---
## Extra Facts
{extra_facts}
"""
