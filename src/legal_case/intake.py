from __future__ import annotations

from email import policy
from email.parser import BytesParser
from pathlib import Path

from .models import SourceItem
from .utils import ensure_dir, safe_filename, unique_path


def collect_sources(input_path: Path, attachment_dir: Path) -> list[SourceItem]:
    if input_path.is_file() and input_path.suffix.lower() == ".eml":
        return import_eml(input_path, attachment_dir)
    if input_path.is_dir():
        sources: list[SourceItem] = []
        for p in sorted(input_path.rglob("*")):
            if p.is_file():
                if p.suffix.lower() == ".eml":
                    sources.extend(import_eml(p, attachment_dir))
                else:
                    sources.append(SourceItem(path=p, original_name=p.name, source_kind="folder", source_ref=str(input_path)))
        return sources
    if input_path.is_file():
        return [SourceItem(path=input_path, original_name=input_path.name, source_kind="file", source_ref=str(input_path.parent))]
    raise FileNotFoundError(input_path)


def import_eml(path: Path, attachment_dir: Path) -> list[SourceItem]:
    ensure_dir(attachment_dir)
    sources = [SourceItem(path=path, original_name=path.name, source_kind="email", source_ref=str(path))]
    msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    attach_root = attachment_dir.resolve()
    for part in msg.iter_attachments():
        raw_name = part.get_filename() or "attachment.bin"
        # The attachment filename is fully attacker-controlled in a forwarded/
        # malicious .eml; sanitize to a bare name so it cannot escape attach_root,
        # then assert containment defensively before any write.
        safe_name = safe_filename(raw_name)
        target = unique_path(attach_root / safe_name)
        if attach_root not in target.resolve().parents:
            continue  # paranoia: refuse anything that still resolves outside
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        target.write_bytes(payload)
        sources.append(SourceItem(path=target, original_name=raw_name, source_kind="email_attachment", source_ref=str(path)))
    return sources
