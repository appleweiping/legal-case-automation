from pathlib import Path

from docx import Document

import legal_case.extractors as extractors
from legal_case import ocr
from legal_case.classifier import classify_text, refine_category
from legal_case.extractors import extract_text
from legal_case.pipeline import payment_summary


def _text_pdf(path: Path, text: str) -> None:
    """Write a one-page PDF with a real text layer (no PDF library needed)."""
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    path.write_bytes(out)


def test_legacy_doc_files_create_pending_task(tmp_path: Path):
    doc = tmp_path / "contract.doc"
    doc.write_bytes(b"legacy binary placeholder")

    result = extract_text(doc)

    assert result.text == ""
    assert result.pending and ".docx" in result.pending


def test_pdf_with_text_layer_is_read_without_ocr(tmp_path: Path, monkeypatch):
    pdf = tmp_path / "receipt.pdf"
    _text_pdf(pdf, "Order paid on 2026-05-01, total 6800 yuan, receipt number TX123456.")
    monkeypatch.setattr(ocr, "ocr_pdf", lambda *_: (_ for _ in ()).throw(AssertionError("OCR not needed")))

    result = extract_text(pdf)

    assert result.method == "pdf_text"
    assert "TX123456" in result.text
    assert result.pending is None


def test_images_become_pending_when_ocr_is_missing(tmp_path: Path, monkeypatch):
    image = tmp_path / "IMG_0001.jpg"
    image.write_bytes(b"not really a jpeg")

    def unavailable(_path):
        raise ocr.OcrUnavailable("not installed")

    monkeypatch.setattr(ocr, "ocr_image", unavailable)
    result = extract_text(image)
    assert result.text == "" and "pip install" in result.pending

    result = extract_text(image, use_ocr=False)
    assert result.text == "" and "关闭了 OCR" in result.pending


def test_ocr_text_is_used_for_images(tmp_path: Path, monkeypatch):
    image = tmp_path / "IMG_0002.png"
    image.write_bytes(b"png")
    monkeypatch.setattr(extractors.ocr, "ocr_image", lambda _p: "支付成功\n收款方 某某公司")

    result = extract_text(image)

    assert result.method == "ocr"
    assert result.pending is None
    assert "支付成功" in result.text


def test_docx_keeps_paragraph_breaks(tmp_path: Path):
    path = tmp_path / "statement.docx"
    doc = Document()
    doc.add_paragraph("第一段：2026年5月1日付款。")
    doc.add_paragraph("第二段：2026年5月5日申请退款。")
    doc.save(path)

    text = extract_text(path).text

    assert "第一段" in text and "第二段" in text
    assert "\n" in text


def test_content_classification_for_unnamed_files():
    assert classify_text("支付成功 ¥6,800.00\n收款方 某某公司\n交易单号 123") == "payment"
    assert classify_text("课程服务协议\n甲方：张三\n乙方：某某公司\n签订日期：2026年5月1日") == "contract"
    assert classify_text("今天天气不错") is None
    # Filename hints win over content; generic types get refined.
    assert refine_category("chat", "支付成功 交易单号") == "chat"
    assert refine_category("image", "支付成功 交易单号") == "payment"


def test_payment_summary_from_ocr_text():
    text = "支付成功\n¥6,800.00\n收款方 某某教育咨询有限公司\n支付时间 2026年5月1日14:29:51"
    assert payment_summary(text) == "付款凭证：2026年5月1日 向某某教育咨询有限公司支付 6800.00 元。"
    assert payment_summary("没有金额") is None


def test_join_rows_keeps_labels_next_to_values():
    boxes = [
        [[40, 100], [120, 100], [120, 130], [40, 130]],  # 收款方 (left)
        [[400, 98], [680, 98], [680, 132], [400, 132]],  # value (right, same line)
        [[300, 200], [420, 200], [420, 240], [300, 240]],  # next line
    ]
    text = ocr._join_rows(boxes, ["收款方", "某某教育咨询有限公司", "完成"])
    assert text == "收款方 某某教育咨询有限公司\n完成"
