# project-context-tools

Pre-generate structured codebase briefs to reduce token usage in Claude Code sessions.

Instead of letting Claude re-explore your codebase from scratch each session, `project-context-tools` (pct) uses your [`codebase-memory-mcp`](https://github.com/DeusData/codebase-memory-mcp) knowledge graph + your own docs to generate concise, accurate briefs via Claude. Those briefs drop straight into context — faster sessions, fewer tokens wasted on rediscovery.

## How it works

```
Your docs + codebase-memory-mcp graph
            ↓
      Claude Sonnet 4.6
            ↓
  ComponentName_brief.md       ← full brief for you / CLAUDE.md
  ComponentName_subagent.md    ← stripped brief for spawned subagents
```

Two delivery modes:

| Mode | Command | When to use |
|------|---------|-------------|
| CLI | `pct brief` | Generate briefs in CI, pre-commit, or on demand |
| MCP server | `pct-mcp` | Let Claude Code call `get_brief` / `regenerate_brief` live |

---

## Prerequisites

- Python 3.11+
- [`codebase-memory-mcp`](https://github.com/DeusData/codebase-memory-mcp) installed and running
- `ANTHROPIC_API_KEY` set in your environment

---

## Install

```bash
pip install project-context-tools
```

Or from source:

```bash
git clone <this-repo>
pip install -e project-context-tools/
```

---

## Quick start (CLI)

```bash
# 1. Scaffold config + git post-commit hook
pct init

# 2. Edit .context-config.yml — fill in your components (see Configuration below)

# 3. Generate briefs
pct brief --component RiskManager   # one component
pct brief --all                     # all components

# 4. Check status
pct status
```

---

## Quick start (MCP server for Claude Code)

Run the MCP server so Claude Code can call brief tools directly:

```bash
pct-mcp
```

Add it to your Claude Code MCP config (`~/.claude/claude_desktop_config.json` or `.claude/settings.json`):

```json
{
  "mcpServers": {
    "project-context-tools": {
      "command": "pct-mcp"
    }
  }
}
```

Claude Code can then call:

| Tool | Description |
|------|-------------|
| `list_components` | List all configured components and brief status |
| `get_brief` | Return a component brief, generating it first if missing |
| `regenerate_brief` | Force-regenerate and return an updated brief |

---

## Configuration

Run `pct init` to scaffold `.context-config.yml`, or copy `.context-config.yml.example`:

```yaml
project_name: algo-trading
output_path: briefs/

mcp_server:
  host: localhost
  port: 8765          # where codebase-memory-mcp is listening

components:
  RiskManager:
    doc_file: docs/RiskManager.md       # human-written documentation (required)
    entry_file: src/risk/manager.py     # primary source file (required)
    extra_facts_dir: docs/facts/risk/   # extra .md/.txt facts (optional)

  OrderExecutor:
    doc_file: docs/OrderExecutor.md
    entry_file: src/execution/executor.py
```

| Field | Required | Description |
|-------|----------|-------------|
| `project_name` | Yes | Human-readable project identifier |
| `output_path` | Yes | Directory where briefs are written |
| `mcp_server.host` | Yes | Host of your `codebase-memory-mcp` server |
| `mcp_server.port` | Yes | Port of your `codebase-memory-mcp` server |
| `components.<Name>.doc_file` | Yes | Path to human-written docs for this component |
| `components.<Name>.entry_file` | Yes | Primary source file for the component |
| `components.<Name>.extra_facts_dir` | No | Directory of additional `.md`/`.txt` fact files |

---

## Output

For each component `Foo`, two files are written to `output_path/`:

- **`Foo_brief.md`** — full brief: Role, Key Files, Public Interface, Internal Architecture, Dependencies, Data Contracts, Known Constraints
- **`Foo_subagent.md`** — stripped-down brief for spawning focused Claude subagents

Reference these files from your `CLAUDE.md` so they load automatically:

```markdown
<!-- CLAUDE.md -->
@briefs/RiskManager_brief.md
@briefs/OrderExecutor_brief.md
```

---

## Git hook (auto-regenerate on commit)

`pct init` installs a `.git/hooks/post-commit` hook that re-indexes your repo after every commit. The hook is a no-op if `codebase-memory-mcp` isn't available.

---

## Development

```bash
pip install -e ".[dev]"
pytest
```

---

## License

MIT
