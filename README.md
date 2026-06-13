<div align="center">

<img src="./assets/banner.png" alt="Legal Case Automation — local-first legal document drafting" width="100%" />

# Legal Case Automation · 法律案件材料自动化

**Turn a pile of messy Chinese consumer-dispute case materials into organized evidence, a missing-evidence checklist, and finalize-ready first-draft legal documents. Local-first. AI optional. Every draft is a review draft.**

[![tests](https://img.shields.io/badge/tests-12%20passing-2fae6a)]() [![license](https://img.shields.io/badge/license-MIT-6b8cff)](./LICENSE) [![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab)]() [![local-first](https://img.shields.io/badge/local--first-no%20data%20egress-0e7c66)]()

[Project site](https://legal-case-automation.vercel.app) · [PRD](./docs/PRD.md) · [Runbook](./docs/RUNBOOK.md)

</div>

Local-first Python tool for Chinese consumer-dispute and legal-consultation material intake, evidence organization, missing-evidence review, and first-draft legal documents.

This project is built for real case files, not demos: it preserves original material copies, keeps AI optional, and treats generated legal text as a review draft.

The static landing page source lives in [`web/`](web/).

## Features

- Import a folder or `.eml` email with attachments.
- Preserve original materials under a generated case workspace.
- Classify common evidence types: email body, chat records, payment proof, contracts, administrative materials, images, audio, video, and other text.
- Extract text from `.txt`, `.md`, `.csv`, `.json`, `.docx`, and `.eml`; create pending review tasks for images, audio, video, PDF, and legacy `.doc` files.
- Generate:
  - case summary
  - timeline
  - evidence directory
  - missing-evidence checklist
  - client follow-up wording
  - human review checklist
- Draft four document types in Markdown and Word:
  - civil complaint
  - administrative reconsideration application
  - duty-performance application / complaint material
  - administrative complaint
- Export structured outputs as Markdown, DOCX, XLSX, and JSON.
- Keep OpenAI and DeepSeek calls optional behind provider adapters.

## Quick Start

From this repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[test]"
.\.venv\Scripts\python -m legal_case.cli init-sample
.\.venv\Scripts\python -m legal_case.cli run --input sample_case\inbox --case-type consumer_fraud --client-name 张三 --opponent-name 某某教育咨询有限公司
```

After `pip install -e .`, the same entry points are installed as console scripts —
`legalcase init-sample` / `legalcase run ...` (alias: `legal-case`) — so you can drop
the `python -m legal_case.cli` prefix.

The run writes a new case workspace under:

```text
workspace/cases/<case-id>_<case-type>/
```

If you reuse a `--case-id`, the tool creates a suffixed directory such as `_2` instead of overwriting an existing case workspace.

## Run Your Own Case

```powershell
.\.venv\Scripts\python -m legal_case.cli run `
  --input D:\cases\incoming_materials `
  --case-type consumer_fraud `
  --case-id CASE-2026-001 `
  --client-name 张三 `
  --opponent-name 某某教育咨询有限公司 `
  --claim-goal "退款、赔偿、承担维权成本"
```

Supported case types:

- `consumer_fraud`
- `product_quality`
- `administrative_inaction`

## Output Layout

```text
workspace/cases/CASE-2026-001_consumer-fraud/
  00_original_email/
  01_original_materials/
  02_ai_results/
  03_case_analysis/
    case_summary.md
    case_summary.docx
    missing_evidence.md
    missing_evidence.docx
    timeline.md
    timeline.xlsx
  04_evidence_directory/
    evidence_directory.md
    evidence_directory.xlsx
  05_document_drafts/
    administrative_complaint.md
    administrative_complaint.docx
    administrative_reconsideration.md
    administrative_reconsideration.docx
    civil_complaint.md
    civil_complaint.docx
    duty_performance_application.md
    duty_performance_application.docx
  06_final_versions/
  REVIEW_CHECKLIST.md
  case_manifest.json
```

## Architecture

```mermaid
flowchart LR
  A[Folder or .eml input] --> B[Intake]
  B --> C[Immutable case workspace copy]
  C --> D[Evidence classifier]
  D --> E[Text extraction or pending media task]
  E --> F[Case analysis]
  F --> G[Missing-evidence rules]
  F --> H[Timeline and evidence directory]
  G --> I[Legal draft templates]
  H --> J[Markdown / DOCX / XLSX / JSON exports]
  I --> J
```

The implementation is intentionally small:

- `legal_case.intake`: folder and `.eml` import, attachment filename hardening
- `legal_case.classifier`: deterministic evidence classification
- `legal_case.extractors`: local text extraction and pending media tasks
- `legal_case.rules`: case-type evidence requirements
- `legal_case.analysis`: summary, timeline, missing-evidence checks
- `legal_case.documents`: draft templates
- `legal_case.exporters`: Markdown, DOCX, XLSX, JSON writers
- `legal_case.llm`: optional OpenAI / DeepSeek adapters

## Privacy and Boundaries

- The default path is fully local. No file is uploaded unless you explicitly configure an API key.
- Original evidence copies are written under `00_original_email` and `01_original_materials`; the pipeline should not modify those after creation.
- AI output is supporting material only. Drafts include missing-evidence and human-review sections because the tool must not invent facts.
- API errors are logged and return `None` to callers; they are not inserted into legal drafts as fake content.
- Do not put real client data in Git. `workspace/`, `.env`, `.agent/`, caches, and build artifacts are ignored.

## Optional AI Providers

Copy the example env file and fill keys locally:

```powershell
Copy-Item config\settings.example.env .env
notepad .env
```

Supported variables:

```text
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.5
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
LLM_TIMEOUT_SECONDS=60
```

`gpt-5.5` is only the default model id, and the tool does not validate it — the value is passed straight through to the provider. Set `OPENAI_MODEL` to a model your account actually has access to (or a lower-cost one). `LLM_TIMEOUT_SECONDS` bounds each request so a hung connection cannot block the run.

## How It Compares

Mature legal document-automation systems such as docassemble are usually interview-to-assembly platforms: they guide a user through structured questions, then assemble documents from the collected answers. Legal Case Automation is evidence-first instead. It starts from messy client material, normalizes the case workspace, identifies missing proof, and drafts reviewable documents from available evidence. A future web interview layer could sit on top of this pipeline, but the core remains local intake and evidence hygiene.

References:

- OpenAI API models: https://developers.openai.com/api/docs/models
- docassemble: https://docassemble.org/

## Development

```powershell
.\.venv\Scripts\python -m pip install -e ".[test]"
.\.venv\Scripts\python -m pytest -q
```

Keep changes small and testable. Prefer deterministic rules for legal/evidence behavior; provider calls should stay optional and isolated behind adapters.
