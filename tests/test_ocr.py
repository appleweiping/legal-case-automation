"""End-to-end OCR checks against the sample screenshots. Skipped without the [ocr] extra."""

import json
from importlib import resources
from pathlib import Path

import pytest

from legal_case import ocr
from legal_case.cli import create_sample
from legal_case.models import CaseContext
from legal_case.pipeline import run_pipeline

pytestmark = [
    pytest.mark.ocr,
    pytest.mark.skipif(not ocr.ocr_available(), reason='needs pip install ".[ocr]"'),
]

SAMPLES = resources.files("legal_case") / "sample_data"


def test_payment_screenshot_is_read():
    with resources.as_file(SAMPLES / "Screenshot_20260501_143012.png") as path:
        text = ocr.ocr_image(Path(path))
    assert "支付成功" in text
    assert "6,800.00" in text
    assert "收款方 某某教育咨询有限公司" in text  # label and value joined on one line
    assert "TX123456" in text


def test_sample_case_with_ocr(tmp_path: Path):
    inbox = tmp_path / "inbox"
    create_sample(inbox)
    context = CaseContext(case_id="OCR", case_type="consumer_fraud", client_name="张三", opponent_name="某某教育咨询有限公司")

    out = run_pipeline(inbox, tmp_path / "ws", context)

    manifest = json.loads((out / "case_manifest.json").read_text(encoding="utf-8"))
    by_name = {item["original_name"]: item for item in manifest["evidence"]}
    screenshot = by_name["Screenshot_20260501_143012.png"]
    scan = by_name["课程服务协议_扫描件.pdf"]

    assert screenshot["category"] == "payment"
    assert screenshot["stored_path"].startswith("01_original_materials/付款凭证/")
    assert screenshot["summary"].startswith("付款凭证：2026年5月1日 向某某教育咨询有限公司支付 6800")
    assert scan["category"] == "contract"
    assert "不予退费" in scan["text"]
    dates = {row["date"] for row in manifest["analysis"]["timeline"]}
    assert "2026-05-10" in dates  # course start date, only present in the scanned contract
