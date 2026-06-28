from pathlib import Path

import pytest

from local_toolbox.tools.scaffold import TemplateError, create_scaffold, parse_template


def test_create_scaffold(tmp_path: Path) -> None:
    template = tmp_path / "template.txt"
    template.write_text(
        "src/\nsrc/demo/\nsrc/demo/__init__.py\nREADME.md\n",
        encoding="utf-8",
    )
    destination = tmp_path / "output"

    result = create_scaffold(template, destination)

    assert (destination / "src/demo").is_dir()
    assert (destination / "src/demo/__init__.py").is_file()
    assert (destination / "README.md").is_file()
    assert len(result.created_files) == 2


def test_dry_run_does_not_write(tmp_path: Path) -> None:
    template = tmp_path / "template.txt"
    template.write_text("src/\nsrc/main.py\n", encoding="utf-8")
    destination = tmp_path / "output"

    result = create_scaffold(template, destination, dry_run=True)

    assert len(result.created_directories) == 1
    assert len(result.created_files) == 1
    assert not destination.exists()


def test_rejects_parent_directory_traversal(tmp_path: Path) -> None:
    template = tmp_path / "template.txt"
    template.write_text("../outside.txt\n", encoding="utf-8")

    with pytest.raises(TemplateError, match="not allowed"):
        parse_template(template)


def test_existing_file_is_skipped_without_overwrite(tmp_path: Path) -> None:
    template = tmp_path / "template.txt"
    template.write_text("README.md\n", encoding="utf-8")
    destination = tmp_path / "output"
    destination.mkdir()
    readme = destination / "README.md"
    readme.write_text("keep me", encoding="utf-8")

    result = create_scaffold(template, destination)

    assert readme.read_text(encoding="utf-8") == "keep me"
    assert result.skipped_files == (readme.resolve(),)
