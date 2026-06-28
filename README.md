# Local AI Toolbox

A small, typed CLI for running trusted local automation tools. It includes:

- A command-oriented and interactive interface
- An explicit tool registry
- Safe subprocess execution without `shell=True`
- A project scaffold generator using path manifests
- Dry-run support and path traversal protection
- Tests and lint/type-check configuration

## Setup

```bash
poetry install
poetry run toolbox --help
poetry run toolbox list
```

To install the command into Poetry's environment:

```bash
poetry run toolbox interactive
```

## Project template format

Use one relative path per line. A trailing slash means directory; any other path means an empty file.

```text
src/
src/my_project/
src/my_project/__init__.py
src/my_project/main.py
tests/
tests/test_main.py
README.md
```

Blank lines and lines beginning with `#` are ignored.

## Generate a scaffold

```bash
poetry run toolbox scaffold examples/python-service.template --destination ./generated/demo --dry-run
poetry run toolbox scaffold examples/python-service.template --destination ./generated/demo
```

## Add an external script

Register commands in `src/local_toolbox/tools/registry.py` as argument lists, not shell strings. This prevents shell interpolation and makes tools easier to expose to agents later.
