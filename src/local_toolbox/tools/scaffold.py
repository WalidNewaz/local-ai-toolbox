from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class TemplateError(ValueError):
    """Raised when a scaffold template contains an unsafe or invalid path."""


@dataclass(frozen=True, slots=True)
class TemplateEntry:
    relative_path: Path
    is_directory: bool


@dataclass(frozen=True, slots=True)
class ScaffoldResult:
    created_directories: tuple[Path, ...]
    created_files: tuple[Path, ...]
    skipped_files: tuple[Path, ...]


def _parse_entry(raw_line: str, line_number: int) -> TemplateEntry | None:
    stripped = raw_line.strip()
    if not stripped or stripped.startswith("#"):
        return None

    normalized = stripped.replace("\\", "/")
    is_directory = normalized.endswith("/")
    normalized = normalized.rstrip("/")

    if not normalized:
        raise TemplateError(f"Line {line_number}: path cannot be empty.")

    relative_path = Path(normalized)
    if relative_path.is_absolute():
        raise TemplateError(f"Line {line_number}: absolute paths are not allowed.")

    if any(part in {"", ".", ".."} for part in relative_path.parts):
        raise TemplateError(
            f"Line {line_number}: '.', '..', and empty path components are not allowed."
        )

    return TemplateEntry(relative_path=relative_path, is_directory=is_directory)


def parse_template(template_path: Path) -> tuple[TemplateEntry, ...]:
    """Parse a line-oriented project template into validated entries."""

    if not template_path.is_file():
        raise TemplateError(f"Template file does not exist: {template_path}")

    entries: list[TemplateEntry] = []
    seen: set[Path] = set()

    for line_number, raw_line in enumerate(
        template_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        entry = _parse_entry(raw_line, line_number)
        if entry is None:
            continue

        if entry.relative_path in seen:
            raise TemplateError(
                f"Line {line_number}: duplicate path: {entry.relative_path.as_posix()}"
            )

        seen.add(entry.relative_path)
        entries.append(entry)

    if not entries:
        raise TemplateError("The template contains no files or directories.")

    return tuple(entries)


def _safe_destination(root: Path, relative_path: Path) -> Path:
    root_resolved = root.resolve()
    target = (root_resolved / relative_path).resolve()

    if not target.is_relative_to(root_resolved):
        raise TemplateError(f"Path escapes the destination directory: {relative_path}")

    return target


def create_scaffold(
    template_path: Path,
    destination: Path,
    *,
    dry_run: bool = False,
    overwrite: bool = False,
) -> ScaffoldResult:
    """Create directories and empty files from a validated path manifest."""

    entries = parse_template(template_path)
    root = destination.expanduser()

    created_directories: list[Path] = []
    created_files: list[Path] = []
    skipped_files: list[Path] = []

    for entry in entries:
        target = _safe_destination(root, entry.relative_path)

        if entry.is_directory:
            if not target.exists():
                created_directories.append(target)
                if not dry_run:
                    target.mkdir(parents=True, exist_ok=True)
            elif not target.is_dir():
                raise TemplateError(f"Expected a directory but found a file: {target}")
            continue

        if target.exists() and target.is_dir():
            raise TemplateError(f"Expected a file but found a directory: {target}")

        if target.exists() and not overwrite:
            skipped_files.append(target)
            continue

        created_files.append(target)
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch(exist_ok=overwrite)

    return ScaffoldResult(
        created_directories=tuple(created_directories),
        created_files=tuple(created_files),
        skipped_files=tuple(skipped_files),
    )
