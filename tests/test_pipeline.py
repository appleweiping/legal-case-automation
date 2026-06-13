from pathlib import Path

from legal_case.cli import create_sample
from legal_case.models import CaseContext
from legal_case.pipeline import run_pipeline


def test_pipeline_sample(tmp_path: Path):
    inbox = tmp_path / "inbox"
    create_sample(inbox)
    context = CaseContext(case_id="CASE-TEST", case_type="consumer_fraud", client_name="张三", opponent_name="某某教育咨询有限公司")
    out = run_pipeline(inbox, tmp_path / "workspace", context)
    assert (out / "case_manifest.json").exists()
    assert (out / "04_evidence_directory" / "evidence_directory.xlsx").exists() or (out / "04_evidence_directory" / "evidence_directory.csv").exists()
    assert (out / "05_document_drafts" / "civil_complaint.md").exists()
    assert (out / "03_case_analysis" / "missing_evidence.md").exists()


def test_create_sample_is_deterministic(tmp_path: Path):
    inbox = tmp_path / "inbox"
    create_sample(inbox)
    first = (inbox / "case_email.eml").read_bytes()

    create_sample(inbox)
    second = (inbox / "case_email.eml").read_bytes()

    assert second == first


def test_pipeline_reuses_case_id_without_overwriting_existing_workspace(tmp_path: Path):
    inbox = tmp_path / "inbox"
    create_sample(inbox)
    output_root = tmp_path / "workspace"

    first = run_pipeline(
        inbox,
        output_root,
        CaseContext(case_id="CASE-TEST", case_type="consumer_fraud", client_name="张三", opponent_name="某某教育咨询有限公司"),
    )
    second = run_pipeline(
        inbox,
        output_root,
        CaseContext(case_id="CASE-TEST", case_type="consumer_fraud", client_name="张三", opponent_name="某某教育咨询有限公司"),
    )

    assert first.name == "CASE-TEST_consumer-fraud"
    assert second.name == "CASE-TEST_consumer-fraud_2"
    assert (first / "01_original_materials").exists()
    assert (second / "01_original_materials").exists()
