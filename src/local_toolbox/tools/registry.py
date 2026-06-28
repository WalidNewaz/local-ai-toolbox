from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

from local_toolbox.core.models import ToolSpec


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


TOOLS: dict[str, ToolSpec] = {
    "python-version": ToolSpec(
        name="python-version",
        description="Print the Python interpreter version used by the toolbox.",
        command=(sys.executable, "--version"),
    ),
    "run-example-script": ToolSpec(
        name="run-example-script",
        description="Run the trusted example Python script bundled with the project.",
        command=(sys.executable, "examples/example_task.py"),
        working_directory=_project_root(),
    ),
}


def get_tool(name: str) -> ToolSpec:
    try:
        return TOOLS[name]
    except KeyError as exc:
        available = ", ".join(sorted(TOOLS))
        raise KeyError(f"Unknown tool '{name}'. Available tools: {available}") from exc


def iter_tools() -> Iterable[ToolSpec]:
    for name in sorted(TOOLS):
        yield TOOLS[name]
