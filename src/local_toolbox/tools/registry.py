from __future__ import annotations

import sys
from collections.abc import Iterable

from local_toolbox.core.models import ToolSpec


TOOLS: dict[str, ToolSpec] = {
    "python-version": ToolSpec(
        name="python-version",
        description="Print the Python interpreter version used by the toolbox.",
        command=(sys.executable, "--version"),
    ),
    "run-example-script": ToolSpec(
        name="run-example-script",
        description="Run the trusted example Python module bundled with the toolbox.",
        command=(
            sys.executable,
            "-m",
            "local_toolbox.bundled_tools.example_task",
        ),
    ),
}


def get_tool(name: str) -> ToolSpec:
    try:
        return TOOLS[name]
    except KeyError as exc:
        available = ", ".join(sorted(TOOLS))
        raise KeyError(
            f"Unknown tool '{name}'. Available tools: {available}"
        ) from exc


def iter_tools() -> Iterable[ToolSpec]:
    for name in sorted(TOOLS):
        yield TOOLS[name]