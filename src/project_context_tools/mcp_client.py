"""MCP client that queries codebase-memory-mcp for structural facts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .server_manager import binary_path


@dataclass
class GraphFacts:
    symbols: str = ""
    dependencies: str = ""
    call_graph: str = ""
    references: str = ""
    file_summary: str = ""


def _server_params() -> StdioServerParameters:
    return StdioServerParameters(command=binary_path(), args=[])


async def _call_tool(session: ClientSession, tool: str, args: dict) -> str:
    result = await session.call_tool(tool, args)
    return "\n".join(
        block.text for block in result.content if hasattr(block, "text")
    )


async def _fetch_facts(
    entry_file: str,
    primary_class: str,
    component_name: str,
    project: str,
) -> GraphFacts:
    entry_stem = Path(entry_file).stem

    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            async def call(tool: str, args: dict) -> str:
                return await _call_tool(session, tool, args)

            classes = await call(
                "search_graph",
                {"label": "Class", "file_pattern": f"*{entry_stem}*", "project": project},
            )
            functions = await call(
                "search_graph",
                {"label": "Function", "file_pattern": f"*{entry_stem}*", "project": project},
            )
            symbols = "\n".join(filter(None, [classes, functions]))

            dependencies = await call(
                "query_graph",
                {
                    "query": (
                        f"MATCH (n)-[:IMPORTS]->(m) "
                        f"WHERE n.file CONTAINS '{entry_stem}' "
                        f"RETURN m LIMIT 50"
                    ),
                    "project": project,
                },
            )

            call_graph = await call(
                "trace_path",
                {
                    "function_name": primary_class or entry_stem,
                    "direction": "outbound",
                    "depth": 3,
                    "project": project,
                },
            )

            references = await call(
                "search_graph",
                {"label": "Function", "name_pattern": f"*{component_name}*", "project": project},
            )

            file_summary = await call("get_architecture", {"project": project})

            return GraphFacts(
                symbols=symbols,
                dependencies=dependencies,
                call_graph=call_graph,
                references=references,
                file_summary=file_summary,
            )


def derive_project_name(repo_path: str) -> str:
    """Derive the project name the server uses: strip leading slash, replace / with -."""
    return str(Path(repo_path).resolve()).lstrip("/").replace("/", "-")


async def _index(repo_path: str) -> None:
    abs_path = str(Path(repo_path).resolve())
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            await session.call_tool("index_repository", {"repo_path": abs_path})


class McpConnectionError(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(f"codebase-memory-mcp error: {detail}")


def fetch_graph_facts(
    entry_file: str,
    primary_class: str,
    component_name: str,
    project: str,
) -> GraphFacts:
    import asyncio
    try:
        return asyncio.run(_fetch_facts(entry_file, primary_class, component_name, project))
    except Exception as exc:
        raise McpConnectionError(str(exc)) from exc


def index_repository(repo_path: str) -> None:
    import asyncio
    try:
        asyncio.run(_index(repo_path))
    except Exception as exc:
        raise McpConnectionError(str(exc)) from exc
