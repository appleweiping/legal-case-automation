"""Attachment names in an .eml are attacker-controlled and must not escape the case folder."""

from __future__ import annotations

import json
from email.message import EmailMessage
from pathlib import Path

from legal_case.intake import import_eml
from legal_case.models import CaseContext
from legal_case.pipeline import run_pipeline
from legal_case.utils import safe_filename


def test_safe_filename_strips_traversal():
    assert safe_filename("../../etc/passwd") == "passwd"
    assert safe_filename(r"..\..\windows\evil.exe") == "evil.exe"
    assert safe_filename("/abs/secret.key") == "secret.key"
    assert safe_filename("") == "attachment.bin"
    assert safe_filename("...") == "attachment.bin"
    assert safe_filename("normal.pdf") == "normal.pdf"


def _eml_with_attachment(filename: str, body: bytes = b"x") -> bytes:
    msg = EmailMessage()
    msg["From"] = "a@b.c"
    msg["To"] = "d@e.f"
    msg["Subject"] = "t"
    msg.set_content("body")
    msg.add_attachment(body, maintype="application", subtype="octet-stream", filename=filename)
    return msg.as_bytes()


def test_import_eml_contains_attachment(tmp_path: Path):
    eml = tmp_path / "m.eml"
    eml.write_bytes(_eml_with_attachment(r"..\..\escape.txt", b"payload"))
    attach_dir = tmp_path / "case" / "attachments"
    sources = import_eml(eml, attach_dir)

    written = [s for s in sources if s.source_kind == "email_attachment"]
    assert written, "attachment should have been written"
    root = attach_dir.resolve()
    for source in written:
        assert root in source.path.resolve().parents, f"{source.path} escaped {root}"
        assert source.original_name == "escape.txt"
    assert not (tmp_path / "escape.txt").exists()


def test_pipeline_keeps_crafted_attachment_inside_case(tmp_path: Path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "m.eml").write_bytes(_eml_with_attachment("../../../outside.txt", "付款 6800 元".encode()))

    out = run_pipeline(inbox, tmp_path / "ws", CaseContext("T", "consumer_fraud", "张三", "商家"), use_ocr=False)

    manifest = json.loads((out / "case_manifest.json").read_text(encoding="utf-8"))
    for item in manifest["evidence"]:
        stored = (out / item["stored_path"]).resolve()
        assert out.resolve() in stored.parents
    assert not list(tmp_path.rglob("outside.txt"))
