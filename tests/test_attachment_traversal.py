"""Regression test: malicious .eml attachment filenames must not escape the
attachment directory (path-traversal hardening, 2026-06-12)."""
from __future__ import annotations

import sys
from email.message import EmailMessage
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from legal_case.intake import import_eml  # noqa: E402
from legal_case.utils import safe_filename  # noqa: E402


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

    written = [s.path for s in sources if s.source_kind == "email_attachment"]
    assert written, "attachment should have been written"
    root = attach_dir.resolve()
    for p in written:
        assert root in p.resolve().parents, f"{p} escaped {root}"
    # the escape sentinel must NOT exist two levels up
    assert not (tmp_path / "escape.txt").exists()


if __name__ == "__main__":
    import tempfile

    test_safe_filename_strips_traversal()
    with tempfile.TemporaryDirectory() as d:
        test_import_eml_contains_attachment(Path(d))
    print("all attachment-traversal tests passed")
