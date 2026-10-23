import json
from pathlib import Path

import pytest

import legal_case.pipeline as pipeline
from legal_case.cli import create_sample, main
from legal_case.llm import LLMSettings, ProviderResult
from legal_case.models import CaseContext
from legal_case.pipeline import run_pipeline


def _context(**overrides) -> CaseContext:
    values = dict(case_id="CASE-TEST", case_type="consumer_fraud", client_name="张三", opponent_name="某某教育咨询有限公司")
    values.update(overrides)
    return CaseContext(**values)


@pytest.fixture
def no_model_calls(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("the offline pipeline must not call a model")

    monkeypatch.setattr(pipeline, "summarize", refuse)


def test_pipeline_sample_offline(tmp_path: Path, no_model_calls):
    inbox = tmp_path / "inbox"
    create_sample(inbox)

    out = run_pipeline(inbox, tmp_path / "workspace", _context(), use_ocr=False)

    for rel in [
        "case_manifest.json",
        "REVIEW_CHECKLIST.md",
        "03_case_analysis/case_summary.docx",
        "03_case_analysis/missing_evidence.md",
        "03_case_analysis/timeline.xlsx",
        "04_evidence_directory/evidence_directory.xlsx",
        "05_document_drafts/civil_complaint.docx",
        "05_document_drafts/administrative_complaint.md",
    ]:
        assert (out / rel).exists(), rel

    manifest = json.loads((out / "case_manifest.json").read_text(encoding="utf-8"))
    # Outputs travel with the case folder, so they must not contain local paths.
    assert str(tmp_path) not in json.dumps(manifest, ensure_ascii=False)
    stored = [item["stored_path"] for item in manifest["evidence"]]
    assert any(p.startswith("00_original_email/") and p.endswith(".eml") for p in stored)
    assert all(not Path(p).is_absolute() for p in stored)

    # The chat log is attached to the email and also in the folder: kept once.
    names = [item["original_name"] for item in manifest["evidence"]]
    assert names.count("聊天记录_退款沟通.txt") == 1

    # With OCR off, screenshots become manual tasks instead of guesses.
    screenshot = next(item for item in manifest["evidence"] if item["original_name"].startswith("Screenshot_"))
    assert screenshot["pending_task"] and screenshot["text"] == ""
    checklist = (out / "REVIEW_CHECKLIST.md").read_text(encoding="utf-8-sig")
    assert "未启用" in checklist
    assert (out / "02_extracted_text" / "pending_tasks.md").exists()
    assert "02_extracted_text/pending_tasks.md" in checklist
    assert "逐字校对图片 OCR 结果" not in checklist


def test_checklist_only_mentions_pending_tasks_when_there_are_some(tmp_path: Path, no_model_calls):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "聊天记录.txt").write_text("2026年5月1日 客服：不满意可以退费。\n2026年5月5日 客服：不能退款。", encoding="utf-8")

    out = run_pipeline(inbox, tmp_path / "workspace", _context(), use_ocr=False)

    assert not (out / "02_extracted_text" / "pending_tasks.md").exists()
    assert "pending_tasks.md" not in (out / "REVIEW_CHECKLIST.md").read_text(encoding="utf-8-sig")
    draft = (out / "05_document_drafts" / "civil_complaint.md").read_text(encoding="utf-8-sig")
    assert draft.startswith("# 民事起诉状（自动生成初稿，需人工审核）")


def test_pipeline_uses_llm_only_when_asked(tmp_path: Path, monkeypatch):
    calls = []

    def fake_summarize(text, instruction, settings):
        calls.append(settings.provider)
        return ProviderResult(content="模型摘要")

    monkeypatch.setattr(pipeline, "summarize", fake_summarize)
    inbox = tmp_path / "inbox"
    create_sample(inbox)

    out = run_pipeline(inbox, tmp_path / "ws", _context(), llm=LLMSettings("deepseek", "deepseek-chat"), use_ocr=False)

    manifest = json.loads((out / "case_manifest.json").read_text(encoding="utf-8"))
    summaries = [item["summary"] for item in manifest["evidence"] if item["text"]]
    assert calls and set(calls) == {"deepseek"}
    assert summaries and all(s == "模型摘要" for s in summaries)
    assert "deepseek / deepseek-chat" in (out / "REVIEW_CHECKLIST.md").read_text(encoding="utf-8-sig")


def test_create_sample_is_deterministic(tmp_path: Path):
    inbox = tmp_path / "inbox"
    create_sample(inbox)
    first = {p.name: p.read_bytes() for p in inbox.iterdir()}

    create_sample(inbox)
    second = {p.name: p.read_bytes() for p in inbox.iterdir()}

    assert second == first
    assert "Screenshot_20260501_143012.png" in first


def test_pipeline_reuses_case_id_without_overwriting_existing_workspace(tmp_path: Path, no_model_calls):
    inbox = tmp_path / "inbox"
    create_sample(inbox)
    output_root = tmp_path / "workspace"

    first = run_pipeline(inbox, output_root, _context(), use_ocr=False)
    second = run_pipeline(inbox, output_root, _context(), use_ocr=False)

    assert first.name == "CASE-TEST_consumer-fraud"
    assert second.name == "CASE-TEST_consumer-fraud_2"
    assert (first / "01_original_materials").exists()
    assert (second / "01_original_materials").exists()


def test_cli_refuses_llm_without_key(tmp_path: Path, capsys):
    create_sample(tmp_path / "inbox")
    with pytest.raises(SystemExit) as exc:
        main(["run", "--input", str(tmp_path / "inbox"), "--llm", "openai", "--no-ocr"])
    assert exc.value.code == 2
    assert "OPENAI_API_KEY" in capsys.readouterr().err


def test_cli_run_offline(tmp_path: Path, capsys, no_model_calls):
    create_sample(tmp_path / "inbox")
    code = main(["run", "--input", str(tmp_path / "inbox"), "--output", str(tmp_path / "ws"), "--case-id", "CLI", "--no-ocr"])
    out = capsys.readouterr().out
    assert code == 0
    assert "LLM: off" in out
    assert "evidence items" in out
