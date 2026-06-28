from pathlib import Path

import pytest

from local_toolbox.tools.scaffold import (
    TemplateEntry,
    TemplateError,
    create_scaffold,
    parse_template,
    render_scaffold_tree,
)


def test_create_scaffold_from_manifest(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template.txt"
    template.write_text(
        "src/\n"
        "src/demo/\n"
        "src/demo/__init__.py\n"
        "README.md\n",
        encoding="utf-8",
    )

    destination = tmp_path / "output"

    result = create_scaffold(
        template,
        destination,
    )

    assert (destination / "src/demo").is_dir()
    assert (
        destination / "src/demo/__init__.py"
    ).is_file()
    assert (destination / "README.md").is_file()
    assert len(result.created_files) == 2


def test_create_scaffold_from_unicode_tree(
    tmp_path: Path,
) -> None:
    template = tmp_path / "tree.txt"
    template.write_text(
        """demo-project/
├── pyproject.toml
├── src/
│   └── demo/
│       ├── __init__.py
│       └── cli.py
└── tests/
    └── test_cli.py

3 directories, 4 files
""",
        encoding="utf-8",
    )

    destination = tmp_path / "output"

    create_scaffold(
        template,
        destination,
    )

    assert (
        destination / "demo-project/src/demo"
    ).is_dir()

    assert (
        destination / "demo-project/src/demo/cli.py"
    ).is_file()

    assert (
        destination / "demo-project/tests/test_cli.py"
    ).is_file()


def test_create_scaffold_from_ascii_tree_without_named_root(
    tmp_path: Path,
) -> None:
    template = tmp_path / "tree.txt"
    template.write_text(
        """.
|-- README.md
|-- src
|   `-- app.py
`-- empty/
""",
        encoding="utf-8",
    )

    destination = tmp_path / "output"

    create_scaffold(
        template,
        destination,
    )

    assert (destination / "README.md").is_file()
    assert (destination / "src").is_dir()
    assert (destination / "src/app.py").is_file()
    assert (destination / "empty").is_dir()


def test_tree_parser_ignores_fences_and_comments(
    tmp_path: Path,
) -> None:
    template = tmp_path / "tree.txt"
    template.write_text(
        """```text
project/
├── src/  # application code
│   └── main.py  # entry point
└── README.md
    """,
        encoding="utf-8",
    )
    entries = parse_template(template)

    assert [
               entry.relative_path.as_posix()
               for entry in entries
           ] == [
               "project",
               "project/src",
               "project/src/main.py",
               "project/README.md",
           ]

def test_dry_run_does_not_write(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template.txt"
    template.write_text(
    "src/\nsrc/main.py\n",
        encoding="utf-8",
    )
    destination = tmp_path / "output"

    result = create_scaffold(
        template,
        destination,
        dry_run=True,
    )

    assert len(result.created_directories) == 1
    assert len(result.created_files) == 1
    assert not destination.exists()


def test_rejects_parent_directory_traversal(
tmp_path: Path,
) -> None:
    template = tmp_path / "template.txt"
    template.write_text(
    "../outside.txt\n",
        encoding="utf-8",
    )
    with pytest.raises(
            TemplateError,
            match="not allowed",
    ):
        parse_template(template)


def test_rejects_malformed_tree_indentation(
    tmp_path: Path,
) -> None:
    template = tmp_path / "tree.txt"
    template.write_text(
        (
            "project/\n"
            "├── src/\n"
            "│   │   └── too-deep.py\n"
        ),
        encoding="utf-8",
    )

    with pytest.raises(
        TemplateError,
        match="tree indentation",
    ):
        parse_template(template)


def test_existing_file_is_skipped_without_overwrite(
tmp_path: Path,
) -> None:
    template = tmp_path / "template.txt"
    template.write_text(
        "README.md\n",
        encoding="utf-8",
    )
    destination = tmp_path / "output"
    destination.mkdir()

    readme = destination / "README.md"
    readme.write_text(
        "keep me",
        encoding="utf-8",
    )

    result = create_scaffold(
        template,
        destination,
    )

    assert (
            readme.read_text(encoding="utf-8")
            == "keep me"
    )

    assert result.skipped_files == (
        readme.resolve(),
    )


def test_create_scaffold_from_indented_tree(
    tmp_path: Path,
) -> None:
    template = tmp_path / "project-layout.template"

    template.write_text(
        (
            "src/\n"
            "  features/\n"
            "    work-transition/\n"
            "      types/\n"
            "        domain.ts\n"
            "        relationships.ts\n"
            "        index.ts\n"
            "\n"
            "      data/\n"
            "        persona.ts\n"
            "        entities.ts\n"
            "        edges.ts\n"
            "        index.ts\n"
            "\n"
            "      components/\n"
            "        layout/\n"
            "        graph/\n"
            "        inspector/\n"
            "\n"
            "      WorkTransitionPrototype.tsx\n"
        ),
        encoding="utf-8",
    )

    destination = tmp_path / "project"

    create_scaffold(
        template,
        destination,
    )

    feature_root = (
        destination
        / "src"
        / "features"
        / "work-transition"
    )

    assert (
        feature_root
        / "types"
        / "domain.ts"
    ).is_file()

    assert (
        feature_root
        / "data"
        / "entities.ts"
    ).is_file()

    assert (
        feature_root
        / "components"
        / "layout"
    ).is_dir()

    assert (
        feature_root
        / "WorkTransitionPrototype.tsx"
    ).is_file()


def test_indented_tree_infers_directories_from_children(
    tmp_path: Path,
) -> None:
    template = tmp_path / "layout.template"

    template.write_text(
        (
            "src\n"
            "  application\n"
            "    main.py\n"
        ),
        encoding="utf-8",
    )

    destination = tmp_path / "output"

    create_scaffold(
        template,
        destination,
    )

    assert (
        destination / "src"
    ).is_dir()

    assert (
        destination
        / "src"
        / "application"
    ).is_dir()

    assert (
        destination
        / "src"
        / "application"
        / "main.py"
    ).is_file()


def test_rejects_inconsistent_space_indentation(
    tmp_path: Path,
) -> None:
    template = tmp_path / "layout.template"

    template.write_text(
        (
            "src/\n"
            "  features/\n"
            "   invalid.ts\n"
        ),
        encoding="utf-8",
    )

    with pytest.raises(
        TemplateError,
        match="inconsistent indentation",
    ):
        parse_template(template)


def test_relative_template_and_destination_use_cwd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = tmp_path / "my-project"

    instructions = (
        project / "agent_instructions"
    )

    instructions.mkdir(parents=True)

    template = (
        instructions
        / "project-layout.template"
    )

    template.write_text(
        (
            "src/\n"
            "  features/\n"
            "    example.ts\n"
        ),
        encoding="utf-8",
    )

    monkeypatch.chdir(project)

    create_scaffold(
        Path(
            "agent_instructions/"
            "project-layout.template"
        ),
        Path("."),
    )

    assert (
        project
        / "src"
        / "features"
        / "example.ts"
    ).is_file()


def test_render_scaffold_tree() -> None:
    entries = (
        TemplateEntry(
            relative_path=Path("src"),
            is_directory=True,
        ),
        TemplateEntry(
            relative_path=Path(
                "src/features/example"
            ),
            is_directory=True,
        ),
        TemplateEntry(
            relative_path=Path(
                "src/features/example/main.py"
            ),
            is_directory=False,
        ),
        TemplateEntry(
            relative_path=Path(
                "src/features/example/components"
            ),
            is_directory=True,
        ),
    )

    output = render_scaffold_tree(
        entries,
        root_label=".",
    )

    assert output == (
        ".\n"
        "└── src/\n"
        "    └── features/\n"
        "        └── example/\n"
        "            ├── components/\n"
        "            └── main.py"
    )

