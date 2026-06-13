from __future__ import annotations

from pathlib import Path

from .analysis import analyze_case
from .classifier import category_dir, classify_path
from .documents import default_proof_purpose, render_all_drafts
from .exporters import export_case_json, export_evidence_directory, export_timeline, markdown_to_docx, write_markdown
from .extractors import extract_text
from .intake import collect_sources
from .llm import provider_status, summarize_with_provider
from .models import CaseContext, EvidenceItem
from .utils import copy_preserve, ensure_dir, now_id, sha256_file, slugify


def run_pipeline(input_path: Path, output_root: Path, context: CaseContext) -> Path:
    if not context.case_id:
        context.case_id = now_id()
    case_slug = f"{context.case_id}_{slugify(context.case_type)}"
    case_dir = ensure_dir(output_root / "cases" / case_slug)
    dirs = create_case_dirs(case_dir)
    attachment_stage = ensure_dir(case_dir / "_staging_attachments")
    sources = collect_sources(input_path, attachment_stage)

    evidence: list[EvidenceItem] = []
    seen_hashes: set[str] = set()
    for index, source in enumerate(sources, start=1):
        category = classify_path(source.path)
        source_hash = sha256_file(source.path)
        if source_hash in seen_hashes:
            continue
        seen_hashes.add(source_hash)
        target_dir = dirs["materials"] / category_dir(category)
        evidence_id = f"E{len(evidence) + 1:03d}"
        target = target_dir / f"{evidence_id}_{source.original_name}"
        stored = copy_preserve(source.path, target)
        text, pending = extract_text(stored, category)
        summary = summarize_text(text, stored.name, pending)
        item = EvidenceItem(
            evidence_id=evidence_id,
            original_name=source.original_name,
            stored_path=stored,
            category=category,
            source_kind=source.source_kind,
            source_ref=source.source_ref,
            sha256=source_hash,
            text=text,
            summary=summary,
            proof_purpose=default_proof_purpose(EvidenceItem(evidence_id, source.original_name, stored, category, source.source_kind, source.source_ref, "")),
            pending_task=pending,
        )
        evidence.append(item)
        if text:
            write_markdown(dirs["ai"] / "文本提取" / f"{evidence_id}_{stored.stem}.md", text)

    analysis = analyze_case(context, evidence)
    write_outputs(case_dir, dirs, context, analysis, evidence)
    return case_dir


def create_case_dirs(case_dir: Path) -> dict[str, Path]:
    mapping = {
        "email": case_dir / "00_original_email",
        "materials": case_dir / "01_original_materials",
        "ai": case_dir / "02_ai_results",
        "casework": case_dir / "03_case_analysis",
        "evidence": case_dir / "04_evidence_directory",
        "drafts": case_dir / "05_document_drafts",
        "final": case_dir / "06_final_versions",
    }
    for path in mapping.values():
        ensure_dir(path)
    for sub in ["图片", "录音", "视频", "聊天记录", "付款凭证", "合同协议", "行政材料", "邮件正文", "文本材料", "其他"]:
        ensure_dir(mapping["materials"] / sub)
    for sub in ["文本提取", "OCR文字识别", "录音转写", "视频摘要", "聊天记录整理"]:
        ensure_dir(mapping["ai"] / sub)
    return mapping


def summarize_text(text: str, filename: str, pending: str | None) -> str:
    if pending:
        return pending
    clean = " ".join(text.split())
    if not clean:
        return f"{filename}: 未提取到可用文本。"
    ai_summary = summarize_with_provider(clean, "请用中文用一两句话概括该证据材料与消费维权/行政或民事争议的关系。不要编造未出现的信息。")
    if ai_summary and not ai_summary.startswith("["):
        return ai_summary.strip()
    return clean[:180]


def write_outputs(case_dir: Path, dirs: dict[str, Path], context: CaseContext, analysis, evidence: list[EvidenceItem]) -> None:
    summary_md = f"# 案件事实摘要\n\n{analysis.summary}\n\n## 争议焦点\n" + "\n".join(f"- {x}" for x in analysis.issues)
    write_markdown(dirs["casework"] / "case_summary.md", summary_md)
    markdown_to_docx(summary_md, dirs["casework"] / "case_summary.docx")

    timeline_md = "# 案件时间线\n\n| 日期 | 事件 | 来源 |\n|---|---|---|\n" + "\n".join(f"| {r['date']} | {r['event']} | {r['source']} |" for r in analysis.timeline)
    write_markdown(dirs["casework"] / "timeline.md", timeline_md)
    export_timeline(dirs["casework"] / "timeline.xlsx", analysis)

    missing_md = "# 缺失证据清单\n\n## 必须补充\n" + "\n".join(f"- {x}" for x in analysis.missing_required or ["暂无"])
    missing_md += "\n\n## 建议补充\n" + "\n".join(f"- {x}" for x in analysis.missing_suggested or ["暂无"])
    missing_md += "\n\n## 客户补证话术\n\n" + analysis.supplement_message
    write_markdown(dirs["casework"] / "missing_evidence.md", missing_md)
    markdown_to_docx(missing_md, dirs["casework"] / "missing_evidence.docx")

    evidence_md = "# 证据目录\n\n| 编号 | 文件名 | 类别 | 证明目的 | 摘要 |\n|---|---|---|---|---|\n"
    for item in evidence:
        evidence_md += f"| {item.evidence_id} | {item.original_name} | {item.category} | {item.proof_purpose} | {item.summary.replace('|', '/')} |\n"
    write_markdown(dirs["evidence"] / "evidence_directory.md", evidence_md)
    export_evidence_directory(dirs["evidence"] / "evidence_directory.xlsx", evidence)

    pending = [item for item in evidence if item.pending_task]
    if pending:
        pending_md = "# 待处理识别任务\n\n" + "\n".join(f"- {item.evidence_id} {item.original_name}: {item.pending_task}" for item in pending)
        pending_md += "\n\n提示：配置 OPENAI_API_KEY 后，可接入 gpt-4o-mini-transcribe / gpt-4o-transcribe-diarize 和视觉模型进行批处理。"
        write_markdown(dirs["ai"] / "pending_tasks.md", pending_md)

    for filename, md in render_all_drafts(context, analysis, evidence).items():
        md_path = dirs["drafts"] / filename
        write_markdown(md_path, md)
        markdown_to_docx(md, md_path.with_suffix(".docx"))

    status = provider_status()
    review_md = f"""# 人工审核清单

- [ ] 核对原被告/申请人/被申请人主体信息。
- [ ] 核对管辖法院或复议机关。
- [ ] 核对诉讼请求金额和计算方式。
- [ ] 核对所有证据原件、来源、完整上下文。
- [ ] 校对音视频转写和图片OCR。
- [ ] 删除或标注无法证实的事实。

## 模型状态

- OpenAI available: {status.openai_available}
- DeepSeek available: {status.deepseek_available}
- OpenAI model: {status.openai_model}
- DeepSeek model: {status.deepseek_model}
"""
    write_markdown(case_dir / "REVIEW_CHECKLIST.md", review_md)
    export_case_json(case_dir / "case_manifest.json", context, analysis, evidence)
