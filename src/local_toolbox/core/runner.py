from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence
from pathlib import Path


class ToolExecutionError(RuntimeError):
    """Raised when a registered external tool cannot be started."""


def run_command(
    command: Sequence[str],
    *,
    arguments: Sequence[str] = (),
    working_directory: Path | None = None,
    environment: dict[str, str] | None = None,
) -> int:
    """Run a trusted executable while inheriting terminal input and output.

    Commands are passed as an argument sequence and never through a shell. This
    avoids shell interpolation and allows interactive child processes to work.
    """

    if not command:
        raise ToolExecutionError("The command cannot be empty.")

    merged_environment = os.environ.copy()
    if environment:
        merged_environment.update(environment)

    try:
        completed = subprocess.run(
            [*command, *arguments],
            cwd=working_directory,
            env=merged_environment,
            check=False,
            shell=False,
        )
    except FileNotFoundError as exc:
        raise ToolExecutionError(f"Executable not found: {command[0]}") from exc
    except OSError as exc:
        raise ToolExecutionError(f"Unable to execute {command[0]}: {exc}") from exc

    return completed.returncode
