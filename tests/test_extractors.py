from pathlib import Path

from legal_case.extractors import extract_text


def test_legacy_doc_files_create_pending_task(tmp_path: Path):
    doc = tmp_path / "contract.doc"
    doc.write_bytes(b"legacy binary placeholder")

    text, pending = extract_text(doc, "text")

    assert text == ""
    assert pending is not None
    assert "Legacy .doc extraction pending" in pending
