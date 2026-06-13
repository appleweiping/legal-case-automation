# Project Agent Instructions

This project is a practical legal-evidence automation tool. Do not build toy demos.

Before changing behavior:
1. Read `README.md`, `docs/PRD.md`, `docs/LEGAL_AND_AI_RESEARCH.md`, and `docs/IMPLEMENTATION_PLAN.md`.
2. Preserve original evidence files. Never modify files under `00_original_email` or `01_original_materials` in generated case workspaces.
3. Treat AI output as draft/supporting material. The system must surface missing evidence and uncertainty instead of inventing facts.
4. Keep paths ASCII when adding new project files.
5. Prefer small, testable Python modules and deterministic rules. LLM calls must be optional and behind provider adapters.
6. For media transcription, follow the installed `transcribe` skill behavior: use OpenAI transcription models when `OPENAI_API_KEY` is present; otherwise create pending tasks.
7. For document generation, follow the installed `documents` skill principles: Word outputs should be structured and readable; render QA is desirable for final customer-facing deliverables.
