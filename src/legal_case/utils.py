from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any


def slugify(value: str, fallback: str = "case") -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or fallback


def now_id(prefix: str = "CASE") -> str:
    return f"{prefix}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_preserve(src: Path, dst: Path) -> Path:
    ensure_dir(dst.parent)
    shutil.copy2(src, dst)
    return dst


def write_json(path: Path, data: Any) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_text_best_effort(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "gb18030", "gbk", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_bytes().decode("utf-8", errors="ignore")


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    i = 2
    while True:
        candidate = path.with_name(f"{stem}_{i}{suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def safe_filename(name: str, fallback: str = "attachment.bin") -> str:
    """Reduce an untrusted (e.g. .eml attachment) filename to a bare, safe name.

    Strips any directory component and parent refs so a crafted name like
    ``..\\..\\evil`` or ``/etc/passwd`` can never escape the target directory.
    """
    # take the last path segment under either separator, drop NUL and controls
    base = re.split(r"[\\/]", str(name))[-1]
    base = base.replace("\x00", "").strip().strip(".")
    # collapse residual traversal tokens and whitespace runs
    base = re.sub(r"\.\.+", ".", base)
    base = re.sub(r"\s+", " ", base).strip()
    return base or fallback
