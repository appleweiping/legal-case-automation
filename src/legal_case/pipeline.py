from __future__ import annotations

import re
import tempfile
from collections.abc import Callable
from pathlib import Path

from . import ocr
from .analysis import analyze_case
from .classifier import category_dir, classify_path, refine_category
from .documents import default_proof_purpose, render_all_drafts
from .exporters import export_case_json, export_evidence_directory, export_timeline, markdown_to_docx, write_markdown
from .extractors import extract_text
from .intake import collect_sources
from .llm import OFFLINE, LLMSettings, summarize
from .models import CaseContext, EvidenceItem
from .utils import copy_preserve, ensure_dir, now_id, sha256_file, slugify, unique_path

SUMMARY_INSTRUCTION = "请用中文用一两句话概括该证据材料与消费维权/行政或民事争议的关系。不要编造未出现的信息。"

Progress = Callable[[str], None]


def run_pipeline(
    input_path: Path,
    output_root: Path,
    context: CaseContext,
    llm: LLMSettings = OFFLINE,
    use_ocr: bool = True,
    progress: Progress | None = None,
) -> Path:
    if not context.case_id:
        context.case_id = now_id()
    case_slug = f"{context.case_id}_{slugify(context.case_type)}"
    case_dir = ensure_dir(unique_path(output_root / "cases" / case_slug))
    dirs = create_case_dirs(case_dir)
    say = progress or (lambda _msg: None)

    evidence: list[EvidenceItem] = []
    seen_hashes: set[str] = set()
    with tempfile.TemporaryDirectory(prefix="legalcase-attachments-") as staging:
        sources = collect_sources(input_path, Path(staging))
        for source in sources:
            source_hash = sha256_file(source.path)
            if source_hash in seen_hashes:
                say(f"  skip  {source.original_name} (duplicate of an earlier file)")
                continue
            seen_hashes.add(source_hash)

            extraction = extract_text(source.path, use_ocr=use_ocr)
            category = refine_category(classify_path(source.path), extraction.text)
            evidence_id = f"E{len(evidence) + 1:03d}"
            if source.source_kind == "email":
                target = dirs["email"] / f"{evidence_id}_{source.original_name}"
            else:
                target = dirs["materials"] / category_dir(category) / f"{evidence_id}_{source.original_name}"
            stored = copy_preserve(source.path, target)

            item = EvidenceItem(
                evidence_id=evidence_id,
                original_name=source.original_name,
                stored_path=stored.relative_to(case_dir),
                category=category,
                source_kind=source.source_kind,
                source_ref=source.source_ref,
                sha256=source_hash,
                text=extraction.text,
                pending_task=extraction.pending,
                metadata={"extraction": extraction.method},
            )
            item.summary = summarize_item(item, llm)
            item.proof_purpose = default_proof_purpose(item)
            evidence.append(item)
            say(f"  {evidence_id}  {category:<14} {extraction.method:<8} {source.original_name}")

            if extraction.text:
                folder = "OCR文字识别" if extraction.method == "ocr" else "文本提取"
                write_markdown(dirs["extracted"] / folder / f"{evidence_id}_{Path(source.original_name).stem}.md", extraction.text)

    analysis = analyze_case(context, evidence)
    write_outputs(case_dir, dirs, context, analysis, evidence, llm, use_ocr)
    return case_dir


def create_case_dirs(case_dir: Path) -> dict[str, Path]:
    mapping = {
        "email": case_dir / "00_original_email",
        "materials": case_dir / "01_original_materials",
        "extracted": case_dir / "02_extracted_text",
        "casework": case_dir / "03_case_analysis",
        "evidence": case_dir / "04_evidence_directory",
        "drafts": case_dir / "05_document_drafts",
        "final": case_dir / "06_final_versions",
    }
    for path in mapping.values():
        ensure_dir(path)
    return mapping


def summarize_item(item: EvidenceItem, llm: LLMSettings = OFFLINE) -> str:
    if item.pending_task and not item.text:
        return item.pending_task
    clean = " ".join(item.text.split())
    if not clean:
        return f"{item.original_name}: 未提取到可用文本。"
    if llm.enabled:
        result = summarize(clean, SUMMARY_INSTRUCTION, llm)
        if result.ok and result.content:
            return result.content.strip()
    if item.category == "payment":
        payment = payment_summary(item.text)
        if payment:
            return payment
    return clean[:180]


AMOUNT_RE = re.compile(r"[¥￥]\s?([\d,]+(?:\.\d{1,2})?)|([\d,]+(?:\.\d{1,2})?)\s?元")
PAYEE_RE = re.compile(r"(?:收款方|收款人|商户名称|对方账户)[:：\s]*([^\s|]{2,40})")
DATE_IN_TEXT_RE = re.compile(r"20\d{2}年\d{1,2}月\d{1,2}日|20\d{2}-\d{1,2}-\d{1,2}")


def payment_summary(text: str) -> str | None:
    """One-line summary of a payment screenshot or receipt, from regex only."""
    amount = AMOUNT_RE.search(text)
    if not amount:
        return None
    value = (amount.group(1) or amount.group(2)).replace(",", "")
    payee = PAYEE_RE.search(text)
    date = DATE_IN_TEXT_RE.search(text)
    parts = ["付款凭证："]
    if date:
        parts.append(f"{date.group(0)} ")
    parts.append(f"向{payee.group(1)}" if payee else "向收款方（未识别）")
    parts.append(f"支付 {value} 元")
    return "".join(parts) + "。"


def write_outputs(
    case_dir: Path,
    dirs: dict[str, Path],
    context: CaseContext,
    analysis,
    evidence: list[EvidenceItem],
    llm: LLMSettings = OFFLINE,
    use_ocr: bool = True,
) -> None:
    summary_md = f"# 案件事实摘要\n\n{analysis.summary}\n\n## 争议焦点\n" + "\n".join(f"- {x}" for x in analysis.issues)
    write_markdown(dirs["casework"] / "case_summary.md", summary_md)
    markdown_to_docx(summary_md, dirs["casework"] / "case_summary.docx")

    timeline_md = "# 案件时间线\n\n| 日期 | 事件 | 来源 |\n|---|---|---|\n" + "\n".join(
        f"| {r['date']} | {r['event'].replace('|', '/')} | {r['source']} |" for r in analysis.timeline
    )
    write_markdown(dirs["casework"] / "timeline.md", timeline_md)
    export_timeline(dirs["casework"] / "timeline.xlsx", analysis)

    missing_md = "# 缺失证据清单\n\n## 必须补充\n" + "\n".join(f"- {x}" for x in analysis.missing_required or ["暂无"])
    missing_md += "\n\n## 建议补充\n" + "\n".join(f"- {x}" for x in analysis.missing_suggested or ["暂无"])
    missing_md += "\n\n## 客户补证话术\n\n" + analysis.supplement_message
    write_markdown(dirs["casework"] / "missing_evidence.md", missing_md)
    markdown_to_docx(missing_md, dirs["casework"] / "missing_evidence.docx")

    evidence_md = "# 证据目录\n\n| 编号 | 文件名 | 类别 | 识别方式 | 证明目的 | 摘要 |\n|---|---|---|---|---|---|\n"
    for item in evidence:
        method = METHOD_LABELS.get(item.metadata.get("extraction", "none"), "")
        evidence_md += (
            f"| {item.evidence_id} | {item.original_name} | {item.category} | {method} | "
            f"{item.proof_purpose} | {item.summary.replace('|', '/').replace(chr(10), ' ')} |\n"
        )
    write_markdown(dirs["evidence"] / "evidence_directory.md", evidence_md)
    export_evidence_directory(dirs["evidence"] / "evidence_directory.xlsx", evidence)

    pending = [item for item in evidence if item.pending_task]
    if pending:
        pending_md = "# 待处理识别任务\n\n" + "\n".join(f"- {item.evidence_id} {item.original_name}：{item.pending_task}" for item in pending)
        write_markdown(dirs["extracted"] / "pending_tasks.md", pending_md)

    for filename, md in render_all_drafts(context, analysis, evidence).items():
        md_path = dirs["drafts"] / filename
        write_markdown(md_path, md)
        markdown_to_docx(md, md_path.with_suffix(".docx"))

    ocr_used = any(item.metadata.get("extraction") == "ocr" for item in evidence)
    if not use_ocr:
        ocr_line = "本次运行关闭了 OCR"
    elif ocr.ocr_available():
        ocr_line = "RapidOCR（本地运行）" + ("，已识别图片/扫描件，请逐字核对" if ocr_used else "")
    else:
        ocr_line = '未安装（pip install "legal-case-automation[ocr]"）'
    # Only list checks that apply to this run.
    checks = [
        "核对原被告/申请人/被申请人主体信息。",
        "核对管辖法院或复议机关。",
        "核对诉讼请求金额和计算方式。",
        "核对所有证据原件、来源、完整上下文。",
    ]
    if ocr_used:
        checks.append("逐字校对图片 OCR 结果（金额、单号、日期最容易认错）。")
    if pending:
        checks.append(f"处理 {dirs['extracted'].name}/pending_tasks.md 中的 {len(pending)} 份待识别材料。")
    checks.append("删除或标注无法证实的事实。")
    review_md = "# 人工审核清单\n\n" + "\n".join(f"- [ ] {check}" for check in checks) + f"""

## 本次运行

- OCR：{ocr_line}
- AI 摘要：{llm.describe()}
"""
    write_markdown(case_dir / "REVIEW_CHECKLIST.md", review_md)
    export_case_json(case_dir / "case_manifest.json", context, analysis, evidence)


METHOD_LABELS = {
    "text": "文本",
    "docx": "Word",
    "eml": "邮件",
    "pdf_text": "PDF文本",
    "ocr": "OCR",
    "none": "未识别",
}
