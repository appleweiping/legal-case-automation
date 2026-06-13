# Runbook

## Environment Setup

```powershell
cd D:\Company\legal-case-automation
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[test]"
```

Use `pip install -e .` when you only need the CLI and not the test runner.

## Sample Run

```powershell
.\.venv\Scripts\python -m legal_case.cli init-sample
.\.venv\Scripts\python -m legal_case.cli run `
  --input sample_case\inbox `
  --case-type consumer_fraud `
  --case-id CASE-DEMO `
  --client-name 张三 `
  --opponent-name 某某教育咨询有限公司
```

Expected output:

```text
workspace/cases/CASE-DEMO_consumer-fraud/
  03_case_analysis/
  04_evidence_directory/
  05_document_drafts/
  REVIEW_CHECKLIST.md
  case_manifest.json
```

If `CASE-DEMO_consumer-fraud` already exists, the new run is written to `CASE-DEMO_consumer-fraud_2`, then `_3`, and so on.

## Real Case Run

```powershell
.\.venv\Scripts\python -m legal_case.cli run `
  --input D:\cases\client-inbox `
  --output workspace `
  --case-type consumer_fraud `
  --case-id CASE-2026-001 `
  --client-name "客户姓名" `
  --opponent-name "相对方名称" `
  --claim-goal "退款、赔偿、承担维权成本" `
  --facts-hint "客户补充的关键事实"
```

## Output Review Checklist

After each run, check:

- `case_manifest.json` exists and has the expected client / opponent metadata.
- `03_case_analysis/case_summary.md` summarizes only available facts.
- `03_case_analysis/missing_evidence.md` lists missing proof instead of hiding gaps.
- `04_evidence_directory/evidence_directory.xlsx` has evidence IDs, hashes, and proof purposes.
- `05_document_drafts/` contains the four `.md` and four `.docx` drafts.
- `REVIEW_CHECKLIST.md` records provider availability and model names.

## Optional Provider Mode

By default, the pipeline is local and makes no provider calls. To enable summaries through provider adapters:

```powershell
Copy-Item config\settings.example.env .env
notepad .env
```

Fill only keys that should be used on this machine. The `.env` file is ignored by Git.

Current defaults:

- `OPENAI_MODEL=gpt-5.5`
- `DEEPSEEK_MODEL=deepseek-chat`

If a provider call fails because of authentication, access, network, or API errors, the error is logged and the pipeline falls back to deterministic local text summaries.

## Tests

```powershell
.\.venv\Scripts\python -m pytest -q
```

No API key is required for the test suite.

## Evidence Safety

- Do not edit files under generated `00_original_email` or `01_original_materials`.
- Keep real client material out of Git.
- Keep `.env`, `workspace/`, `.agent/`, caches, and build metadata uncommitted.
- Treat all generated legal documents as drafts requiring human review.
