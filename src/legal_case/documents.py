from __future__ import annotations

from .models import CaseAnalysis, CaseContext, EvidenceItem


def render_all_drafts(context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> dict[str, str]:
    return {
        "civil_complaint.md": civil_complaint(context, analysis, evidence),
        "administrative_reconsideration.md": administrative_reconsideration(context, analysis, evidence),
        "duty_performance_application.md": duty_performance_application(context, analysis, evidence),
        "administrative_complaint.md": administrative_complaint(context, analysis, evidence),
    }


def evidence_section(evidence: list[EvidenceItem]) -> str:
    lines = []
    for item in evidence:
        purpose = item.proof_purpose or default_proof_purpose(item)
        lines.append(f"{item.evidence_id}. {item.original_name}：{purpose}。来源：{item.source_kind}；哈希：{item.sha256[:12]}。")
    return "\n".join(lines) if lines else "暂无证据材料。"


def warning_section(analysis: CaseAnalysis) -> str:
    if not analysis.review_warnings:
        return "无系统级警告，但仍需人工审核事实、请求、主体和管辖。"
    return "\n".join(f"- {w}" for w in analysis.review_warnings)


def civil_complaint(context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> str:
    return f"""# 民事起诉状（自动生成初稿，需人工审核）

原告：{context.client_name}，身份信息、住所、联系方式：待补充。

被告：{context.opponent_name}，统一社会信用代码/身份信息、住所、联系方式：待补充。

## 诉讼请求

1. 判令被告向原告承担退款、赔偿或继续履行等民事责任，具体金额和计算方式待补充。
2. 判令被告承担本案诉讼费用。
3. 其他请求：{context.claim_goal or '待结合证据和法律依据补充。'}

## 事实与理由

{analysis.summary}

本案争议焦点包括：{'; '.join(analysis.issues)}。现有材料显示，原告与被告之间存在消费或服务交易关系，但仍需结合订单、付款、宣传承诺、沟通记录和售后处理情况进一步核实。

## 证据和证据来源

{evidence_section(evidence)}

## 待补事实/证据

必须补充：{', '.join(analysis.missing_required) if analysis.missing_required else '暂无'}。

建议补充：{', '.join(analysis.missing_suggested) if analysis.missing_suggested else '暂无'}。

## 人工审核提示

{warning_section(analysis)}

此致

有管辖权的人民法院

具状人：{context.client_name}

日期：待补充
"""


def administrative_reconsideration(context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> str:
    agency = context.agency_name or "被申请行政机关（待补充）"
    return f"""# 行政复议申请书（自动生成初稿，需人工审核）

申请人：{context.client_name}，身份信息、住所、联系方式：待补充。

被申请人：{agency}。

## 复议请求

1. 请求确认被申请人未依法履行处理投诉举报/履职申请职责违法，或撤销/变更相关处理答复。
2. 请求责令被申请人在法定期限内依法处理并书面答复。
3. 其他请求：{context.claim_goal or '待补充。'}

## 事实与理由

{analysis.summary}

申请人曾就相关消费争议或违法线索向行政机关提交材料。现有材料需重点核实提交时间、提交渠道、签收/受理凭证、答复内容及是否超过处理期限。

## 证据目录摘要

{evidence_section(evidence)}

## 待补事实/证据

必须补充：{', '.join(analysis.missing_required) if analysis.missing_required else '暂无'}。

建议补充：{', '.join(analysis.missing_suggested) if analysis.missing_suggested else '暂无'}。

## 人工审核提示

{warning_section(analysis)}

此致

有管辖权的行政复议机关

申请人：{context.client_name}

日期：待补充
"""


def duty_performance_application(context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> str:
    agency = context.agency_name or "相关行政机关（待补充）"
    return f"""# 举报履职申请书（自动生成初稿，需人工审核）

申请人/举报人：{context.client_name}，联系方式：待补充。

被申请履职机关：{agency}。

## 申请事项

请求贵机关依法对{context.opponent_name or '被举报对象'}涉嫌违法/侵害消费者权益事项进行调查处理，并将处理结果书面告知申请人。

## 事实与线索

{analysis.summary}

## 已提交/拟提交证据

{evidence_section(evidence)}

## 需要补充的材料

{analysis.supplement_message}

申请人：{context.client_name}

日期：待补充
"""


def administrative_complaint(context: CaseContext, analysis: CaseAnalysis, evidence: list[EvidenceItem]) -> str:
    agency = context.agency_name or "被告行政机关（待补充）"
    court = context.court_name or "有管辖权的人民法院"
    return f"""# 行政起诉状（自动生成初稿，需人工审核）

原告：{context.client_name}，身份信息、住所、联系方式：待补充。

被告：{agency}，住所地、法定代表人：待补充。

## 诉讼请求

1. 请求确认被告未依法履行法定职责违法，或撤销相关行政处理/答复。
2. 请求判令被告依法履行处理职责并作出书面答复。
3. 本案诉讼费用由被告承担。

## 事实与理由

{analysis.summary}

本案需要重点核实：原告是否已提交明确申请或举报、被告是否具有法定职责、被告是否收到材料、是否逾期或处理明显不充分。

## 证据和证据来源

{evidence_section(evidence)}

## 待补事实/证据

必须补充：{', '.join(analysis.missing_required) if analysis.missing_required else '暂无'}。

建议补充：{', '.join(analysis.missing_suggested) if analysis.missing_suggested else '暂无'}。

## 人工审核提示

{warning_section(analysis)}

此致

{court}

具状人：{context.client_name}

日期：待补充
"""


def default_proof_purpose(item: EvidenceItem) -> str:
    mapping = {
        "payment": "证明付款、交易金额、交易时间等事实",
        "chat": "证明双方沟通、承诺、退款或售后协商过程",
        "contract": "证明合同关系、服务内容和权利义务约定",
        "administrative": "证明投诉举报、履职申请、受理或行政答复情况",
        "image": "证明商品状态、宣传内容、聊天截图或其他视觉事实",
        "audio": "证明通话或现场沟通内容，需以转写文本和原始录音共同核对",
        "video": "证明现场情况、商品瑕疵或沟通过程，需进一步提取关键帧/转写",
        "email": "证明材料提交、沟通往来和附件来源",
    }
    return mapping.get(item.category, "证明与案件相关的事实，具体证明目的待人工确认")
