import json
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf-8"
    ) as temp:
        json.dump(data, temp, indent=2, ensure_ascii=False, allow_nan=False)
        temp.write("\n")
    os.replace(temp.name, path)


def now():
    return datetime.now(timezone.utc).isoformat()
