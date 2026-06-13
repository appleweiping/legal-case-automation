from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CaseRule:
    case_type: str
    label: str
    issues: list[str]
    required_evidence: list[str]
    common_missing: list[str]
    documents: list[str]


RULES: dict[str, CaseRule] = {
    "consumer_fraud": CaseRule(
        case_type="consumer_fraud",
        label="消费欺诈/虚假宣传",
        issues=["是否存在虚假宣传、诱导消费、承诺不兑现", "是否已付款以及损失范围", "商家是否拒绝退款或售后"],
        required_evidence=["身份信息/联系方式", "订单或合同", "付款凭证", "宣传页面或承诺内容", "完整聊天记录或沟通记录", "退款/售后沟通记录"],
        common_missing=["宣传页面原图或链接", "商家明确承诺的完整上下文", "付款凭证交易号", "退款申请和拒绝处理记录"],
        documents=["民事起诉状", "投诉举报材料", "证据目录"],
    ),
    "product_quality": CaseRule(
        case_type="product_quality",
        label="产品质量纠纷",
        issues=["商品是否存在质量问题", "质量问题是否影响使用或造成损失", "售后是否拒绝或不当处理"],
        required_evidence=["订单或合同", "付款凭证", "商品照片/视频", "检测记录或维修记录", "售后沟通记录"],
        common_missing=["瑕疵形成时间说明", "售后拒绝证据", "损失计算依据"],
        documents=["民事起诉状", "证据目录"],
    ),
    "administrative_inaction": CaseRule(
        case_type="administrative_inaction",
        label="投诉举报后行政机关不履职",
        issues=["是否向有管辖权机关提交投诉/举报/履职申请", "行政机关是否收到材料", "是否超过处理期限", "答复是否充分"],
        required_evidence=["投诉举报或履职申请原件", "提交/送达/签收凭证", "行政机关答复或未答复事实", "相关基础消费/交易证据"],
        common_missing=["邮寄回执/平台提交截图", "行政机关受理或签收凭证", "超期时间计算依据", "申请事项与法定职责对应关系"],
        documents=["举报履职申请书", "行政复议申请书", "行政起诉状"],
    ),
}


def get_rule(case_type: str) -> CaseRule:
    return RULES.get(case_type, RULES["consumer_fraud"])


def list_case_types() -> list[str]:
    return sorted(RULES)
