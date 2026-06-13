# PRD: Legal Case Automation

## 1. Background

Target users handle Chinese consumer disputes, legal-consultation intake, civil complaint preparation, and administrative complaint / reconsideration workflows. Client evidence usually arrives as mixed files or forwarded emails: screenshots, chat logs, payment proof, contracts, platform pages, administrative replies, audio, video, and free-form explanations.

The core product problem is not "write a lawsuit automatically." It is: client materials are incomplete, scattered, and difficult to review. A useful tool must preserve originals, structure evidence, surface gaps, and create drafts that a human can verify.

## 2. Product Goals

- Create a repeatable local-first intake pipeline for folders and `.eml` files.
- Preserve original evidence copies in a predictable case workspace.
- Classify and catalog evidence with IDs, hashes, source metadata, summaries, and proof purposes.
- Extract text when safe and local; mark media / unsupported files as pending tasks rather than guessing.
- Generate missing-evidence lists based on case type.
- Produce first-draft legal documents that clearly mark review needs and missing facts.
- Export artifacts that are easy to inspect, edit, and archive: Markdown, Word, Excel, and JSON.

## 3. Non-Goals

- No automatic final legal judgment.
- No claim that generated drafts are filing-ready.
- No invented facts or evidence.
- No cloud upload, telemetry, or SaaS storage by default.
- No law-firm collaboration, permission system, or web UI in the current CLI version.

## 4. Current Scope

### P0 Implemented

- Folder import.
- `.eml` import with attachment extraction.
- Attachment filename sanitization against path traversal.
- Evidence classification for common consumer/legal-dispute material types.
- Text extraction for `.txt`, `.md`, `.csv`, `.json`, `.docx`, and `.eml`.
- Pending tasks for PDF, images, audio, video, and legacy `.doc`.
- Case summary, timeline, missing-evidence checklist, and client follow-up wording.
- Evidence directory exports.
- Four legal draft templates:
  - civil complaint
  - administrative reconsideration application
  - duty-performance application / complaint material
  - administrative complaint
- Markdown, DOCX, XLSX, and JSON outputs.
- Optional OpenAI / DeepSeek summary adapter with logged failures and deterministic fallback.

### P1 Candidate Work

- OCR and vision processing for screenshots and PDFs when an API key is configured.
- Audio/video transcription following the project transcription policy.
- Template versioning and jurisdiction-specific document packs.
- Better date/entity extraction for timeline construction.
- Search across generated case workspaces.

### P2 Candidate Work

- Local web UI.
- Guided interview layer.
- Multi-user review workflow.
- Optional integration with a mature document-assembly engine.

## 5. Acceptance Criteria

- Given the sample input, `python -m legal_case.cli init-sample` followed by `run` creates a full case workspace.
- Original material copies are stored under `00_original_email` / `01_original_materials` and are not overwritten by rerunning the same case ID.
- Each evidence item has an ID, category, source, SHA-256 hash, proof purpose, and summary or pending task.
- Missing required and suggested evidence is generated from the selected case type.
- Draft documents contain review warnings and missing-fact / missing-evidence sections.
- No API key is required for tests or the happy-path sample run.
- Provider errors are logged and do not appear as legal-draft content.
