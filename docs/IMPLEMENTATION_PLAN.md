# Implementation Plan

## Current Architecture

```text
input folder / .eml
  -> intake and attachment staging
  -> case workspace creation
  -> original material copy
  -> evidence classification
  -> text extraction or pending task
  -> case analysis and missing-evidence rules
  -> evidence directory and timeline
  -> legal draft rendering
  -> Markdown / DOCX / XLSX / JSON exports
```

## Module Map

- `legal_case.cli`: CLI entry point and sample-case creation.
- `legal_case.intake`: folder import, `.eml` parsing, attachment staging, filename sanitization.
- `legal_case.classifier`: deterministic evidence type classification.
- `legal_case.extractors`: local text extraction and pending media / unsupported-file tasks.
- `legal_case.rules`: case-type evidence requirements and common missing-evidence rules.
- `legal_case.analysis`: summary, timeline, missing-evidence checks, client supplement wording.
- `legal_case.documents`: legal draft templates and proof-purpose wording.
- `legal_case.exporters`: Markdown, Word, Excel, CSV fallback, and JSON exports.
- `legal_case.llm`: optional OpenAI / DeepSeek provider adapters.
- `legal_case.utils`: hashing, slugging, path helpers, safe filenames.

## Implemented Quality Gates

- Editable install works with `pip install -e .`.
- Test extra installs pytest with `pip install -e ".[test]"`.
- Unit tests cover:
  - classifier behavior
  - missing-evidence detection
  - sample pipeline output
  - repeated case IDs without overwriting an existing workspace
  - `.eml` attachment traversal hardening
  - LLM provider failure contract
  - `.env` loading
  - legacy `.doc` pending-task behavior

## Design Rules

- Preserve originals. Generated analysis and drafts must be separate from copied evidence.
- Prefer deterministic local rules over model calls.
- Provider adapters return content or `None` / typed failure; exception text must not enter generated legal content.
- When evidence cannot be read locally, create a pending task and surface uncertainty.
- Keep project files ASCII-named unless there is a strong reason to preserve Chinese sample material names.

## Near-Term Engineering Work

1. Add OCR / PDF text extraction behind an explicit local or provider adapter.
2. Add OpenAI transcription integration only when `OPENAI_API_KEY` is present; otherwise keep pending tasks.
3. Split document templates into versioned template files once the current Python templates stabilize.
4. Add stricter schema validation for `case_manifest.json`.
5. Add a local search/index command for generated workspaces.
