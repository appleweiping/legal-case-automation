from __future__ import annotations

import re
from collections import Counter

from .classifier import category_dir
from .models import CaseAnalysis, CaseContext, EvidenceItem
from .rules import get_rule

# Wording that shows a requirement is met even when its label never appears.
REQUIREMENT_HINTS = {
    "付款凭证交易号": ["交易单号", "交易号", "订单号", "流水号"],
    "退款申请和拒绝处理记录": ["申请退款", "不能退款", "拒绝退款", "不予退"],
}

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

# Longest alternatives first, so "5月10日" is not read as "5月1".
DATE_RE = re.compile(r"(20\d{2}[年\-/\.](?:1[0-2]|0?[1-9])[月\-/\.](?:3[01]|[12]\d|0?[1-9])(?!\d)日?)")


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

    summary = build_summary(context, evidence, rule.label, timeline)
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


def build_summary(context: CaseContext, evidence: list[EvidenceItem], label: str, timeline: list[dict[str, str]] | None = None, max_rows: int = 12) -> str:
    """Plain summary: who, what was received, and the dated facts in order."""
    counts = Counter(category_dir(item.category) for item in evidence)
    count_text = "、".join(f"{name}{n}份" for name, n in sorted(counts.items())) or "暂无"
    lines = [
        f"本案初步归类为{label}。当事人：{context.client_name}；相对方：{context.opponent_name}。"
        f"已收材料{len(evidence)}份（{count_text}）。"
    ]
    dated = [row for row in (timeline if timeline is not None else build_timeline(evidence)) if row["source"] != "system"]
    if dated:
        lines.append("按时间整理的事实线索（均需对照原件核实）：")
        lines.extend(f"- {row['date']}：{row['event']}（{row['source']}）" for row in dated[:max_rows])
        if len(dated) > max_rows:
            lines.append(f"- 另有 {len(dated) - max_rows} 条，见时间线。")
    else:
        lines.append("现有材料未识别出明确日期，需要客户补充关键时间点。")
    dated_sources = {row["source"] for row in dated}
    others = [item for item in evidence if item.evidence_id not in dated_sources and item.category != "email"]
    if others:
        lines.append("其他材料：")
        lines.extend(f"- {item.evidence_id} {item.original_name}：{_clip(item.summary or item.pending_task or '', 70)}" for item in others)
    if context.facts_hint:
        lines.append(f"用户补充事实：{context.facts_hint}")
    return "\n".join(lines)


def build_timeline(evidence: list[EvidenceItem], max_rows_per_item: int = 8) -> list[dict[str, str]]:
    """One row per dated line of text, sorted by date.

    A chat log with four dated messages gives four rows; a payment receipt gives
    one row carrying its one-line summary.
    """
    keyed: list[tuple[tuple[int, int, int], str, dict[str, str]]] = []
    for item in evidence:
        seen: set[tuple[str, str]] = set()
        count = 0
        for line in _dated_lines(item.text):
            for match in DATE_RE.finditer(line):
                key = _date_key(match.group(1))
                if key is None:
                    continue
                if item.category == "payment" and item.summary:
                    event = item.summary
                else:
                    event = _clip(line)
                date = f"{key[0]}-{key[1]:02d}-{key[2]:02d}"
                if (date, event) in seen or count >= max_rows_per_item:
                    continue
                seen.add((date, event))
                count += 1
                keyed.append((key, item.evidence_id, {"date": date, "event": event, "source": item.evidence_id}))
    rows = [row for _key, _source, row in sorted(keyed, key=lambda entry: (entry[0], entry[1]))]
    if not rows:
        rows.append({"date": "待补充", "event": "现有材料未稳定识别出明确日期，需要客户补充关键时间点。", "source": "system"})
    return rows


def _dated_lines(text: str) -> list[str]:
    lines = []
    for raw in (text or "").splitlines():
        for part in re.split(r"(?<=[。！？])", raw):
            if DATE_RE.search(part):
                lines.append(part.strip())
    return lines


def _date_key(raw: str) -> tuple[int, int, int] | None:
    numbers = re.findall(r"\d+", raw)
    if len(numbers) < 3:
        return None
    year, month, day = (int(n) for n in numbers[:3])
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return None
    return year, month, day


def _clip(line: str, limit: int = 90) -> str:
    clean = re.sub(r"\s+", " ", line).strip()
    return clean if len(clean) <= limit else clean[: limit - 1] + "…"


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
    if any(hint in text_blob for hint in REQUIREMENT_HINTS.get(req, [])):
        return True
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
