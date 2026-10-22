from pathlib import Path

from legal_case.analysis import analyze_case, build_timeline
from legal_case.classifier import classify_path
from legal_case.models import CaseContext, EvidenceItem


def test_classify_payment_and_chat():
    assert classify_path(Path("付款凭证_微信支付.txt")) == "payment"
    assert classify_path(Path("微信聊天记录.png")) == "chat"


def test_missing_evidence_detects_gap():
    context = CaseContext(case_id="T", case_type="consumer_fraud", client_name="张三", opponent_name="商家")
    evidence = [EvidenceItem("E001", "付款凭证.txt", Path("x"), "payment", "folder", "", "abc", text="付款6800元")]
    analysis = analyze_case(context, evidence)
    assert "宣传页面或承诺内容" in analysis.missing_required
    assert "完整聊天记录或沟通记录" in analysis.missing_required


def test_timeline_has_one_row_per_dated_line_in_date_order():
    chat = EvidenceItem(
        "E002", "chat.txt", Path("x"), "chat", "folder", "", "h2",
        text="2026年5月10日 客服：已经开课不能退。\n2026年5月1日 客服：不满意可以退。",
    )
    payment = EvidenceItem(
        "E001", "pay.png", Path("y"), "payment", "folder", "", "h1",
        text="支付时间 2026年5月1日14:29", summary="付款凭证：2026年5月1日 向某公司支付 6800 元。",
    )

    rows = build_timeline([chat, payment])

    assert [r["date"] for r in rows] == ["2026-05-01", "2026-05-01", "2026-05-10"]
    assert rows[0]["source"] == "E001" and rows[0]["event"].startswith("付款凭证")
    assert rows[2]["event"] == "2026年5月10日 客服：已经开课不能退。"
