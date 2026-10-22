from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SourceItem:
    path: Path
    original_name: str
    source_kind: str
    source_ref: str = ""


@dataclass
class EvidenceItem:
    evidence_id: str
    original_name: str
    stored_path: Path
    category: str
    source_kind: str
    source_ref: str
    sha256: str
    text: str = ""
    summary: str = ""
    proof_purpose: str = ""
    happened_at: str | None = None
    pending_task: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["stored_path"] = Path(self.stored_path).as_posix()
        return data


@dataclass
class CaseContext:
    case_id: str
    case_type: str
    client_name: str
    opponent_name: str
    claim_goal: str = ""
    agency_name: str = ""
    court_name: str = ""
    facts_hint: str = ""


@dataclass
class CaseAnalysis:
    summary: str
    issues: list[str]
    timeline: list[dict[str, str]]
    missing_required: list[str]
    missing_suggested: list[str]
    supplement_message: str
    review_warnings: list[str]
