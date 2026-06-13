from __future__ import annotations

import re
from collections import Counter

from .models import CaseAnalysis, CaseContext, EvidenceItem
from .rules import get_rule

CATEGORY_TO_REQUIREMENT = {
    "payment": ["付款凭证"],
    "chat": ["聊天记录", "沟通记录", "退款", "售后"],
    "contract": ["订单", "合同", "协议"],
    "administrative": ["投诉", "举报", "履职", "行政机关", "答复", "签收", "受理"],
    "image": ["照片", "视频", "宣传页面", "商品"],
    "video": ["视频", "商品"],
    "email": ["提交", "沟通", "邮件"],
    "text": ["申请", "记录", "说明"],
}

DATE_RE = re.compile(r"(20\d{2}[年\-/\.](?:0?[1-9]|1[0-2])[月\-/\.](?:0?[1-9]|[12]\d|3[01])日?)")


def analyze_case(context: CaseContext, evidence: list[EvidenceItem]) -> CaseAnalysis:
    rule = get_rule(context.case_type)
    text_blob = "\n".join(item.text or item.summary or item.original_name for item in evidence)
    present_terms = set()
    for item in evidence:
        present_terms.update(CATEGORY_TO_REQUIREMENT.get(item.category, []))
        present_terms.add(item.category)
        present_terms.add(item.original_name)
        if item.text:
            present_terms.update(_keyword_hits(item.text))

    missing_required = [req for req in rule.required_evidence if not _requirement_present(req, present_terms, text_blob)]
    missing_suggested = [req for req in rule.common_missing if not _requirement_present(req, present_terms, text_blob)]
    timeline = build_timeline(evidence)
    warnings = []
    if missing_required:
        warnings.append("存在必须证据缺失，文书只能作为初稿，提交前应补齐或说明不能补齐的原因。")
    if any(item.pending_task for item in evidence):
        warnings.append("存在图片/音视频/PDF等未完成识别任务，事实摘要可能不完整。")

    summary = build_summary(context, evidence, rule.label)
    supplement = build_supplement_message(context, missing_required, missing_suggested)
    return CaseAnalysis(
        summary=summary,
        issues=rule.issues,
        timeline=timeline,
        missing_required=missing_required,
        missing_suggested=missing_suggested,
        supplement_message=supplement,
        review_warnings=warnings,
    )


def build_summary(context: CaseContext, evidence: list[EvidenceItem], label: str) -> str:
    counts = Counter(item.category for item in evidence)
    count_text = "、".join(f"{k}:{v}" for k, v in sorted(counts.items())) or "暂无材料"
    extracted = [item.summary or _first_sentence(item.text) for item in evidence if item.summary or item.text]
    key = "；".join(x for x in extracted[:5] if x)
    if not key:
        key = "目前材料主要为文件清单，图片/音视频/PDF仍需进一步识别或人工补充说明。"
    hint = f" 用户补充事实：{context.facts_hint}" if context.facts_hint else ""
    return f"本案初步归类为{label}。当事人：{context.client_name}；相对方/被告：{context.opponent_name}。已收材料统计：{count_text}。初步事实线索：{key}。{hint}".strip()


def build_timeline(evidence: list[EvidenceItem]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for item in evidence:
        dates = []
        if item.happened_at:
            dates.append(item.happened_at)
        if item.text:
            dates.extend(DATE_RE.findall(item.text))
        if dates:
            for d in sorted(set(dates))[:3]:
                rows.append({"date": d, "event": item.summary or _first_sentence(item.text) or item.original_name, "source": item.evidence_id})
    if not rows:
        rows.append({"date": "待补充", "event": "现有材料未稳定识别出明确日期，需要客户补充关键时间点。", "source": "system"})
    return rows


def build_supplement_message(context: CaseContext, missing_required: list[str], missing_suggested: list[str]) -> str:
    lines = [f"您好，为了把{context.opponent_name or '相对方'}相关案件材料整理完整，并提高后续文书质量，请您补充以下材料："]
    if missing_required:
        lines.append("\n必须补充：")
        lines.extend(f"{i + 1}. {item}" for i, item in enumerate(missing_required))
    if missing_suggested:
        lines.append("\n建议补充：")
        lines.extend(f"{i + 1}. {item}" for i, item in enumerate(missing_suggested))
    lines.append("\n请尽量提供原始截图/原始文件，不要只发局部裁剪图；聊天记录请包含上下文、对方身份信息和时间。")
    return "\n".join(lines)


def _requirement_present(req: str, present_terms: set[str], text_blob: str) -> bool:
    parts = re.split(r"[/、和或]+", req)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if any(part in term for term in present_terms) or part in text_blob:
            return True
    return False


def _keyword_hits(text: str) -> set[str]:
    keys = ["付款", "支付", "订单", "合同", "协议", "宣传", "承诺", "退款", "售后", "投诉", "举报", "复议", "答复", "受理", "签收", "聊天", "微信"]
    return {k for k in keys if k in text}


def _first_sentence(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return ""
    parts = re.split(r"[。！？!?\n]", clean)
    return parts[0][:160]
