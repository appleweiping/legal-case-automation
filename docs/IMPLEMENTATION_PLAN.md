# Implementation Plan

## Architecture

```text
input email/folder
  -> intake
  -> immutable original archive
  -> evidence classifier
  -> text/media extraction
  -> case fact builder
  -> missing evidence checker
  -> evidence directory + timeline
  -> document draft generator
  -> exports and review checklist
```

## Modules

- `legal_case.cli`: command line entry.
- `legal_case.intake`: `.eml` and folder import.
- `legal_case.classifier`: deterministic evidence type classifier.
- `legal_case.extractors`: text/docx/email extraction and media pending tasks.
- `legal_case.rules`: case-type evidence requirements.
- `legal_case.analysis`: summary, timeline, missing evidence, supplement message.
- `legal_case.documents`: legal document draft templates.
- `legal_case.exporters`: Markdown, Word, Excel, JSON outputs.
- `legal_case.llm`: optional OpenAI/DeepSeek adapters.

## Validation

- Unit tests cover classification, missing evidence, and end-to-end sample run.
- No API key is required for tests.
- Real API integration is isolated behind adapters and can be smoke-tested later with redacted samples.
