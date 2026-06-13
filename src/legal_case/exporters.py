from __future__ import annotations

from pathlib import Path

try:
    from docx import Document
except Exception:  # pragma: no cover - dependency fallback
    Document = None

try:
    from openpyxl import Workbook
except Exception:  # pragma: no cover - dependency fallback
    Workbook = None

from .models import CaseAnalysis, CaseContext, EvidenceItem
from .utils import ensure_dir, write_json


def write_markdown(path: Path, content: str) -> None:
    ensure_dir(path.parent)
    path.write_text(content, encoding="utf-8-sig")


def markdown_to_docx(markdown: str, path: Path) -> None:
    ensure_dir(path.parent)
    if Document is None:
        path.with_suffix(".md").write_text(markdown, encoding="utf-8")
        return
    doc = Document()
    for line in markdown.splitlines():
        raw = line.rstrip()
        if not raw:
            continue
        if raw.startswith("# "):
            doc.add_heading(raw[2:], level=1)
        elif raw.startswith("## "):
            doc.add_heading(raw[3:], level=2)
        elif raw.startswith("- "):
            doc.add_paragraph(raw[2:], style="List Bullet")
        elif raw[:3].rstrip(".").isdigit() and ". " in raw[:5]:
            doc.add_paragraph(raw, style="List Number")
        else:
            doc.add_paragraph(raw)
    doc.save(path)


def export_evidence_directory(path: Path, evidence: list[EvidenceItem]) -> None:
    ensure_dir(path.parent)
    if Workbook is None:
        csv_path = path.with_suffix(".csv")
        rows = [["证据编号", "文件名", "类别", "来源", "证明目的", "摘要", "SHA256", "路径"]]
        rows.extend([[item.evidence_id, item.original_name, item.category, item.source_kind, item.proof_purpose, item.summary, item.sha256, str(item.stored_path)] for item in evidence])
        _write_csv(csv_path, rows)
        return
    wb = Workbook()
    ws = wb.active
    ws.title = "证据目录"
    ws.append(["证据编号", "文件名", "类别", "来源", "证明目的", "摘要", "SHA256", "路径"])
    for item in evidence:
        ws.append([item.evidence_id, item.original_name, item.category, item.source_kind, item.proof_purpose, item.summary, item.sha256, str(item.stored_path)])
    widths = [12, 28, 12, 14, 36, 48, 18, 70]
    for col, width in enumerate(widths, start=1):
        ws.column_dimensions[chr(64 + col)].width = width
    wb.save(path)


def export_timeline(path: Path, analysis: CaseAnalysis) -> None:
    ensure_dir(path.parent)
    if Workbook is None:
        rows = [["日期", "事件", "来源证据"]]
        rows.extend([[row.get("date", ""), row.get("event", ""), row.get("source", "")] for row in analysis.timeline])
        _write_csv(path.with_suffix(".csv"), rows)
        return
    wb = Workbook()
    ws = wb.active
    ws.title = "案件时间线"
    ws.append(["日期", "事件", "来源证据"])
    for row in analysis.timeline:
        ws.append([row.get("date", ""), row.get("event", ""), row.get("source", "")])
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 80
    ws.column_dimensions["C"].width = 16
    wb.save(path)


def export_case_json(path: Path, context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> None:
    write_json(
        path,
        {
            "context": context.__dict__,
            "analysis": analysis.__dict__,
            "evidence": [item.to_dict() for item in evidence],
        },
    )


def _write_csv(path: Path, rows: list[list[str]]) -> None:
    def esc(value: str) -> str:
        value = str(value).replace('"', '""')
        return f'"{value}"'

    path.write_text("\n".join(",".join(esc(cell) for cell in row) for row in rows), encoding="utf-8-sig")
