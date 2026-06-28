from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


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


@dataclass(frozen=True, slots=True)
class _TreeNode:
    line_number: int
    depth: int
    name: str
    has_directory_marker: bool


_TREE_LINE_RE = re.compile(
    r"^(?P<prefix>(?:(?:│   |\|   |    ))*)"
    r"(?P<branch>├── |└── |\|-- |`-- |\+-- |\\-- )"
    r"(?P<name>.+?)\s*$"
)

_TREE_SUMMARY_RE = re.compile(
    r"^\d+\s+director(?:y|ies)(?:,\s+\d+\s+files?)?$|"
    r"^\d+\s+files?(?:,\s+\d+\s+director(?:y|ies))?$",
    re.IGNORECASE,
)

_INLINE_COMMENT_RE = re.compile(r"\s+#.*$")


def _is_ignorable_line(raw_line: str) -> bool:
    stripped = raw_line.strip()

    return (
        not stripped
        or stripped.startswith("#")
        or stripped.startswith("```")
        or bool(_TREE_SUMMARY_RE.fullmatch(stripped))
    )


def _clean_name(value: str) -> str:
    """Remove common LLM annotations from a represented path."""

    return _INLINE_COMMENT_RE.sub("", value).strip()


def _validated_relative_path(value: str, line_number: int) -> Path:
    normalized = value.replace("\\", "/").strip()

    while normalized.startswith("./"):
        normalized = normalized[2:]

    normalized = normalized.rstrip("/")

    if not normalized:
        raise TemplateError(
            f"Line {line_number}: path cannot be empty."
        )

    pure_path = PurePosixPath(normalized)

    if pure_path.is_absolute():
        raise TemplateError(
            f"Line {line_number}: absolute paths are not allowed."
        )

    if any(part in {"", ".", ".."} for part in pure_path.parts):
        raise TemplateError(
            f"Line {line_number}: '.', '..', and empty path "
            "components are not allowed."
        )

    return Path(*pure_path.parts)


def _parse_manifest(lines: list[str]) -> list[TemplateEntry]:
    entries: list[TemplateEntry] = []

    for line_number, raw_line in enumerate(lines, start=1):
        if _is_ignorable_line(raw_line):
            continue

        stripped = _clean_name(raw_line.strip())
        normalized = stripped.replace("\\", "/")
        is_directory = normalized.endswith("/")

        relative_path = _validated_relative_path(
            stripped,
            line_number,
        )

        entries.append(
            TemplateEntry(
                relative_path=relative_path,
                is_directory=is_directory,
            )
        )

    return entries


def _parse_tree(lines: list[str]) -> list[TemplateEntry]:
    meaningful_lines = [
        (line_number, raw_line.rstrip())
        for line_number, raw_line in enumerate(lines, start=1)
        if not _is_ignorable_line(raw_line)
    ]

    if not meaningful_lines:
        return []

    first_line_number, first_line = meaningful_lines[0]
    first_match = _TREE_LINE_RE.fullmatch(first_line)

    root_path: Path | None = None
    nodes_start = 0

    if first_match is None:
        root_name = _clean_name(first_line.strip())

        if root_name not in {".", "./"}:
            root_path = _validated_relative_path(
                root_name,
                first_line_number,
            )

        nodes_start = 1

    nodes: list[_TreeNode] = []

    for line_number, raw_line in meaningful_lines[nodes_start:]:
        match = _TREE_LINE_RE.fullmatch(raw_line)

        if match is None:
            raise TemplateError(
                f"Line {line_number}: expected a tree branch "
                "such as '├── name'."
            )

        name = _clean_name(match.group("name"))
        normalized_name = name.replace("\\", "/")
        has_directory_marker = normalized_name.endswith("/")

        name = name.rstrip("/\\")

        if not name:
            raise TemplateError(
                f"Line {line_number}: tree entry name cannot be empty."
            )

        prefix = match.group("prefix")

        nodes.append(
            _TreeNode(
                line_number=line_number,
                depth=len(prefix) // 4,
                name=name,
                has_directory_marker=has_directory_marker,
            )
        )

    if nodes and nodes[0].depth != 0:
        raise TemplateError(
            f"Line {nodes[0].line_number}: the first tree entry "
            "must be at the root level."
        )

    entries: list[TemplateEntry] = []

    if root_path is not None:
        entries.append(
            TemplateEntry(
                relative_path=root_path,
                is_directory=True,
            )
        )

    directory_by_depth: dict[int, Path] = {
        -1: root_path if root_path is not None else Path()
    }

    for index, node in enumerate(nodes):
        previous_depth = (
            nodes[index - 1].depth
            if index > 0
            else -1
        )

        if node.depth > previous_depth + 1:
            raise TemplateError(
                f"Line {node.line_number}: tree indentation "
                "jumps more than one level."
            )

        parent = directory_by_depth.get(node.depth - 1)

        if parent is None:
            raise TemplateError(
                f"Line {node.line_number}: tree entry has "
                "no directory parent."
            )

        name_path = _validated_relative_path(
            node.name,
            node.line_number,
        )

        relative_path = parent / name_path

        next_depth = (
            nodes[index + 1].depth
            if index + 1 < len(nodes)
            else -1
        )

        is_directory = (
            node.has_directory_marker
            or next_depth > node.depth
        )

        for depth in tuple(directory_by_depth):
            if depth >= node.depth:
                del directory_by_depth[depth]

        if is_directory:
            directory_by_depth[node.depth] = relative_path

        entries.append(
            TemplateEntry(
                relative_path=relative_path,
                is_directory=is_directory,
            )
        )

    return entries


def _validate_entries(
    entries: list[TemplateEntry],
) -> tuple[TemplateEntry, ...]:
    if not entries:
        raise TemplateError(
            "The template contains no files or directories."
        )

    by_path: dict[Path, TemplateEntry] = {}

    for entry in entries:
        if entry.relative_path in by_path:
            raise TemplateError(
                f"Duplicate path: "
                f"{entry.relative_path.as_posix()}"
            )

        by_path[entry.relative_path] = entry

    for entry in entries:
        for parent in entry.relative_path.parents:
            if parent == Path("."):
                break

            parent_entry = by_path.get(parent)

            if (
                parent_entry is not None
                and not parent_entry.is_directory
            ):
                raise TemplateError(
                    f"File cannot contain child paths: "
                    f"{parent.as_posix()}"
                )

    return tuple(entries)


def parse_template(
    template_path: Path,
) -> tuple[TemplateEntry, ...]:
    """Parse a path manifest or Unicode/ASCII tree representation."""

    if not template_path.is_file():
        raise TemplateError(
            f"Template file does not exist: {template_path}"
        )

    lines = template_path.read_text(
        encoding="utf-8"
    ).splitlines()

    uses_tree_format = any(
        _TREE_LINE_RE.fullmatch(line.rstrip())
        for line in lines
    )

    entries = (
        _parse_tree(lines)
        if uses_tree_format
        else _parse_manifest(lines)
    )

    return _validate_entries(entries)


def _safe_destination(
    root: Path,
    relative_path: Path,
) -> Path:
    root_resolved = root.resolve()
    target = (root_resolved / relative_path).resolve()

    if not target.is_relative_to(root_resolved):
        raise TemplateError(
            f"Path escapes the destination directory: "
            f"{relative_path}"
        )

    return target


def create_scaffold(
    template_path: Path,
    destination: Path,
    *,
    dry_run: bool = False,
    overwrite: bool = False,
) -> ScaffoldResult:
    """Create directories and files from a project template."""

    entries = parse_template(template_path)
    root = destination.expanduser()

    created_directories: list[Path] = []
    created_files: list[Path] = []
    skipped_files: list[Path] = []

    for entry in entries:
        target = _safe_destination(
            root,
            entry.relative_path,
        )

        if entry.is_directory:
            if not target.exists():
                created_directories.append(target)

                if not dry_run:
                    target.mkdir(
                        parents=True,
                        exist_ok=True,
                    )

            elif not target.is_dir():
                raise TemplateError(
                    f"Expected a directory but found a file: "
                    f"{target}"
                )

            continue

        if target.exists() and target.is_dir():
            raise TemplateError(
                f"Expected a file but found a directory: "
                f"{target}"
            )

        if target.exists() and not overwrite:
            skipped_files.append(target)
            continue

        created_files.append(target)

        if not dry_run:
            target.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            target.touch(exist_ok=overwrite)

    return ScaffoldResult(
        created_directories=tuple(created_directories),
        created_files=tuple(created_files),
        skipped_files=tuple(skipped_files),
    )