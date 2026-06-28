from pathlib import Path

import pytest
from typer.testing import CliRunner

from local_toolbox.cli import app


runner = CliRunner()


def test_scaffold_command_uses_current_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "my-project"
    instructions = project / "agent_instructions"

    instructions.mkdir(parents=True)

    template = instructions / "project-layout.template"
    template.write_text(
        (
            "src/\n"
            "  app/\n"
            "    main.py\n"
        ),
        encoding="utf-8",
    )

    monkeypatch.chdir(project)

    result = runner.invoke(
        app,
        [
            "scaffold",
            "agent_instructions/project-layout.template",
            "--destination",
            ".",
        ],
    )

    assert result.exit_code == 0, result.output
    assert (project / "src/app/main.py").is_file()


# def test_scaffold_command_dry_run_uses_current_directory(
#     tmp_path: Path,
#     monkeypatch: pytest.MonkeyPatch,
# ) -> None:
#     project = tmp_path / "my-project"
#     instructions = project / "agent_instructions"
#
#     instructions.mkdir(parents=True)
#
#     template = instructions / "project-layout.template"
#     template.write_text(
#         (
#             "src/\n"
#             "  app/\n"
#             "    main.py\n"
#         ),
#         encoding="utf-8",
#     )
#
#     monkeypatch.chdir(project)
#
#     result = runner.invoke(
#         app,
#         [
#             "scaffold",
#             "agent_instructions/project-layout.template",
#             "--destination",
#             ".",
#             "--dry-run",
#         ],
#     )
#
#     assert result.exit_code == 0, result.output
#     assert not (project / "src").exists()


def test_scaffold_command_dry_run_displays_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "my-project"
    instructions = project / "agent_instructions"

    instructions.mkdir(parents=True)

    template = (
        instructions
        / "project-layout.template"
    )

    template.write_text(
        (
            "src/\n"
            "  app/\n"
            "    main.py\n"
            "    services/\n"
        ),
        encoding="utf-8",
    )

    monkeypatch.chdir(project)

    result = runner.invoke(
        app,
        [
            "scaffold",
            "agent_instructions/project-layout.template",
            "--destination",
            ".",
            "--dry-run",
        ],
    )

    assert result.exit_code == 0, result.output

    assert (
        "Dry run: no files or directories "
        "were created."
        in result.output
    )

    assert ".\n" in result.output
    assert "└── src/" in result.output
    assert "└── app/" in result.output
    assert "├── main.py" in result.output
    assert "└── services/" in result.output

    assert not (project / "src").exists()

