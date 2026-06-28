from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ToolHandler = Callable[[list[str]], int]


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """Metadata and execution strategy for a registered tool."""

    name: str
    description: str
    handler: ToolHandler | None = None
    command: tuple[str, ...] | None = None
    working_directory: Path | None = None
    environment: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        strategies = sum(value is not None for value in (self.handler, self.command))
        if strategies != 1:
            raise ValueError("A tool must define exactly one of handler or command.")
