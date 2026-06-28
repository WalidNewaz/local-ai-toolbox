from __future__ import annotations

from datetime import UTC, datetime


def main() -> None:
    print(f"Example task executed at {datetime.now(UTC).isoformat()}")


if __name__ == "__main__":
    main()
