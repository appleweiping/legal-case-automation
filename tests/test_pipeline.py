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
