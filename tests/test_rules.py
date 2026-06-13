from pathlib import Path

from legal_case.analysis import analyze_case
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
