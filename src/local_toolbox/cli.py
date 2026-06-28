from __future__ import annotations

from pathlib import Path
import shlex
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from local_toolbox.core.runner import ToolExecutionError, run_command
from local_toolbox.tools.registry import get_tool, iter_tools
from local_toolbox.tools.scaffold import (
    ScaffoldResult,
    TemplateError,
    create_scaffold,
    render_scaffold_tree,
)

app = typer.Typer(
    help="Path to a path manifest or tree-style project template.",
    no_args_is_help=True,
)
console = Console()


def _destination_tree_label(
    destination: Path,
) -> str:
    raw_value = str(destination)

    if raw_value in {".", "./"}:
        return "."

    expanded = destination.expanduser()
    label = expanded.as_posix().rstrip("/")

    return label or "."


def _execute_registered_tool(name: str, arguments: list[str]) -> int:
    try:
        tool = get_tool(name)
    except KeyError as exc:
        console.print(f"[red]{exc.args[0]}[/red]")
        return 2

    console.print(f"[bold]Running:[/bold] {tool.name}")

    if tool.handler is not None:
        return tool.handler(arguments)

    assert tool.command is not None
    try:
        return run_command(
            tool.command,
            arguments=arguments,
            working_directory=tool.working_directory,
            environment=tool.environment,
        )
    except ToolExecutionError as exc:
        console.print(f"[red]{exc}[/red]")
        return 1


@app.command("list")
def list_tools() -> None:
    """List every registered tool."""

    table = Table(title="Registered tools")
    table.add_column("Name", style="bold")
    table.add_column("Description")

    for tool in iter_tools():
        table.add_row(tool.name, tool.description)

    console.print(table)


@app.command(context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
def run(
    context: typer.Context,
    name: Annotated[str, typer.Argument(help="Registered tool name.")],
) -> None:
    """Run a registered tool and pass through trailing arguments."""

    exit_code = _execute_registered_tool(name, list(context.args))
    raise typer.Exit(exit_code)


@app.command()
def scaffold(
    template: Annotated[
        Path,
        typer.Argument(
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
            resolve_path=True,
            help="Path to the project-template text file.",
        ),
    ],
    destination: Annotated[
        Path,
        typer.Option("--destination", "-d", help="Directory to create or update."),
    ] = Path("."),
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Show changes without writing to disk."),
    ] = False,
    overwrite: Annotated[
        bool,
        typer.Option("--overwrite", help="Allow existing files to be touched."),
    ] = False,
) -> None:
    """Create an empty structure from a path manifest or tree representation."""

    try:
        result = create_scaffold(
            template_path=template,
            destination=destination,
            dry_run=dry_run,
            overwrite=overwrite,
        )
    except TemplateError as exc:
        console.print(f"[red]Template error:[/red] {exc}")
        raise typer.Exit(2) from exc

    if dry_run:
        typer.echo(
            "Dry run: no files or directories were created."
        )
        typer.echo()

        tree_output = render_scaffold_tree(
            result.entries,
            root_label=_destination_tree_label(
                destination
            ),
        )

        typer.echo(tree_output)
        return

    mode = "Planned" if dry_run else "Created"
    console.print(f"[bold green]{mode} scaffold under {destination.expanduser()}[/bold green]")

    for path in result.created_directories:
        console.print(f"  [blue]directory[/blue] {path}")
    for path in result.created_files:
        console.print(f"  [green]file[/green]      {path}")
    for path in result.skipped_files:
        console.print(f"  [yellow]skipped[/yellow]   {path}")

    console.print(
        f"Directories: {len(result.created_directories)}; "
        f"files: {len(result.created_files)}; "
        f"skipped: {len(result.skipped_files)}"
    )


@app.command()
def interactive() -> None:
    """Open a simple interactive tool picker."""

    tools = list(iter_tools())
    if not tools:
        console.print("[yellow]No tools are registered.[/yellow]")
        raise typer.Exit(0)

    console.print("[bold]Local AI Toolbox[/bold]")
    for index, tool in enumerate(tools, start=1):
        console.print(f"{index}. [bold]{tool.name}[/bold] — {tool.description}")
    console.print("0. Exit")

    while True:
        selection = typer.prompt("Select a tool", default="0")
        if selection == "0":
            return

        try:
            selected_index = int(selection) - 1
            tool = tools[selected_index]
        except (ValueError, IndexError):
            console.print("[red]Enter one of the displayed numbers.[/red]")
            continue

        raw_arguments = typer.prompt(
            "Arguments (space-separated; leave blank for none)", default=""
        )
        arguments = shlex.split(raw_arguments) if raw_arguments else []
        exit_code = _execute_registered_tool(tool.name, arguments)
        console.print(f"[bold]Exit code:[/bold] {exit_code}")


if __name__ == "__main__":
    app()
