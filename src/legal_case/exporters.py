from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from .models import CaseAnalysis, CaseContext, EvidenceItem
from .utils import ensure_dir, write_json

EVIDENCE_HEADER = ["证据编号", "文件名", "类别", "来源", "识别方式", "证明目的", "摘要", "SHA256", "存放位置"]
EVIDENCE_WIDTHS = [10, 30, 12, 16, 10, 34, 56, 18, 56]


def write_markdown(path: Path, content: str) -> None:
    ensure_dir(path.parent)
    path.write_text(content, encoding="utf-8-sig")


def markdown_to_docx(markdown: str, path: Path) -> None:
    """Write a small subset of Markdown (headings, bullets, numbered lines, tables) to Word."""
    ensure_dir(path.parent)
    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    table_rows: list[list[str]] = []

    def flush_table() -> None:
        rows = [r for r in table_rows if not all(set(cell) <= {"-", ":", " "} for cell in r)]
        table_rows.clear()
        if not rows:
            return
        table = doc.add_table(rows=len(rows), cols=len(rows[0]))
        table.style = "Table Grid"
        for r, row in enumerate(rows):
            for c, cell in enumerate(row[: len(rows[0])]):
                table.cell(r, c).text = cell
                if r == 0:
                    for run in table.cell(r, c).paragraphs[0].runs:
                        run.bold = True

    for line in markdown.splitlines():
        raw = line.rstrip()
        if raw.startswith("|") and raw.endswith("|"):
            table_rows.append([cell.strip() for cell in raw.strip("|").split("|")])
            continue
        if table_rows:
            flush_table()
        if not raw:
            continue
        if raw.startswith("# "):
            doc.add_heading(raw[2:], level=1)
        elif raw.startswith("## "):
            doc.add_heading(raw[3:], level=2)
        elif raw.startswith("- [ ] "):
            doc.add_paragraph("☐ " + raw[6:], style="List Bullet")
        elif raw.startswith("- "):
            doc.add_paragraph(raw[2:], style="List Bullet")
        else:
            doc.add_paragraph(raw)
    if table_rows:
        flush_table()
    doc.save(path)


def _evidence_row(item: EvidenceItem) -> list[str]:
    return [
        item.evidence_id,
        item.original_name,
        item.category,
        item.source_kind,
        item.metadata.get("extraction", ""),
        item.proof_purpose,
        item.summary,
        item.sha256,
        Path(item.stored_path).as_posix(),
    ]


def export_evidence_directory(path: Path, evidence: list[EvidenceItem]) -> None:
    ensure_dir(path.parent)
    wb = Workbook()
    ws = wb.active
    ws.title = "证据目录"
    ws.append(EVIDENCE_HEADER)
    for item in evidence:
        ws.append(_evidence_row(item))
    for col, width in enumerate(EVIDENCE_WIDTHS, start=1):
        ws.column_dimensions[chr(64 + col)].width = width
    _style_sheet(ws)
    wb.save(path)


def export_timeline(path: Path, analysis: CaseAnalysis) -> None:
    ensure_dir(path.parent)
    wb = Workbook()
    ws = wb.active
    ws.title = "案件时间线"
    ws.append(["日期", "事件", "来源证据"])
    for row in analysis.timeline:
        ws.append([row.get("date", ""), row.get("event", ""), row.get("source", "")])
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 80
    ws.column_dimensions["C"].width = 12
    _style_sheet(ws)
    wb.save(path)


def _style_sheet(ws) -> None:
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"


def export_case_json(path: Path, context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> None:
    write_json(
        path,
        {
            "context": context.__dict__,
            "analysis": analysis.__dict__,
            "evidence": [item.to_dict() for item in evidence],
        },
    )
