from __future__ import annotations

from email import policy
from email.parser import BytesParser
from pathlib import Path

from .models import SourceItem
from .utils import ensure_dir, safe_filename, unique_path

# Files that phones, Windows and macOS drop into folders on their own.
IGNORED_NAMES = {".ds_store", "thumbs.db", "desktop.ini"}


def collect_sources(input_path: Path, attachment_dir: Path) -> list[SourceItem]:
    """List every input file. ``source_ref`` is kept relative so outputs carry no local paths."""
    if input_path.is_file() and input_path.suffix.lower() == ".eml":
        return import_eml(input_path, attachment_dir)
    if input_path.is_dir():
        sources: list[SourceItem] = []
        for p in sorted(input_path.rglob("*")):
            if not p.is_file() or p.name.lower() in IGNORED_NAMES or p.name.startswith("~$"):
                continue
            if p.suffix.lower() == ".eml":
                sources.extend(import_eml(p, attachment_dir, ref=p.relative_to(input_path).as_posix()))
            else:
                sources.append(SourceItem(path=p, original_name=p.name, source_kind="folder", source_ref=p.relative_to(input_path).as_posix()))
        return sources
    if input_path.is_file():
        return [SourceItem(path=input_path, original_name=input_path.name, source_kind="file", source_ref=input_path.name)]
    raise FileNotFoundError(input_path)


def import_eml(path: Path, attachment_dir: Path, ref: str | None = None) -> list[SourceItem]:
    ensure_dir(attachment_dir)
    ref = ref or path.name
    sources = [SourceItem(path=path, original_name=path.name, source_kind="email", source_ref=ref)]
    msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    attach_root = attachment_dir.resolve()
    for part in msg.iter_attachments():
        raw_name = part.get_filename() or "attachment.bin"
        # The attachment filename is fully attacker-controlled in a forwarded/
        # malicious .eml; sanitize to a bare name so it cannot escape attach_root,
        # then check containment again before writing.
        safe_name = safe_filename(raw_name)
        target = unique_path(attach_root / safe_name)
        if attach_root not in target.resolve().parents:
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        target.write_bytes(payload)
        sources.append(SourceItem(path=target, original_name=safe_name, source_kind="email_attachment", source_ref=ref))
    return sources
