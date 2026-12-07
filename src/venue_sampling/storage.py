"""Read and persist reproducible JSON records."""

import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


def read(path: str | Path) -> Any:
    """Load a UTF-8 JSON document.

    Args:
        path: Local JSON file path.

    Returns:
        Decoded document.
    """
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path: str | Path, data: object) -> None:
    """Atomically write UTF-8 JSON to a local file.

    Args:
        path: Local JSON file path.
        data: JSON-serializable content.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf-8"
    ) as temp:
        json.dump(data, temp, indent=2, ensure_ascii=False, allow_nan=False)
        temp.write("\n")
    Path(temp.name).replace(path)


def now() -> str:
    """Return the current UTC time as an ISO 8601 string.

    Returns:
        UTC timestamp.
    """
    return datetime.now(UTC).isoformat()
