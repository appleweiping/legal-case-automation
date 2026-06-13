# Legal and AI Boundary Notes

This file records product boundaries that affect implementation decisions. It is not legal advice.

## Source Notes

- OpenAI API models documentation, checked 2026-06-13: `gpt-5.5` is listed as a valid API model ID. The project keeps it as the default `OPENAI_MODEL`, while allowing local override through `.env`.
- OpenAI transcription model names used in configuration remain optional: `gpt-4o-mini-transcribe` and `gpt-4o-transcribe-diarize`.
- docassemble is a mature open-source guided-interview and document-assembly platform built around Python, YAML, and Markdown. This project is not trying to replace that model; it focuses first on evidence intake and local case-workspace hygiene.

## Product Boundaries

1. Evidence organization comes before document generation. A polished draft without sufficient evidence is a product failure.
2. Electronic evidence should preserve source path, source kind, original filename, hash, and any extraction/transcription status.
3. Chat records, emails, payment proof, platform screenshots, and administrative replies need surrounding context. The system should request missing context rather than infer it.
4. Media recognition must produce pending tasks unless a configured local/provider adapter actually performs OCR or transcription.
5. Provider output must be treated as draft support. It should never silently replace deterministic missing-evidence rules.
6. Provider errors must be logged and must not be written into legal drafts as if they were content.

## Drafting Boundary

Generated documents should always include:

- parties / agency / court fields that remain explicitly pending when not provided
- factual summary limited to available evidence and user-provided facts
- evidence list with source references
- missing-fact and missing-evidence sections
- human review warnings

The current templates are intentionally conservative. They are designed to help a lawyer or legal worker review, revise, and finalize the case, not to automate filing.
