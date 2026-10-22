from __future__ import annotations

from pathlib import Path

CATEGORY_DIRS = {
    "image": "图片",
    "audio": "录音",
    "video": "视频",
    "chat": "聊天记录",
    "payment": "付款凭证",
    "contract": "合同协议",
    "administrative": "行政材料",
    "email": "邮件正文",
    "text": "文本材料",
    "other": "其他",
}

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".amr"}
VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv"}
TEXT_EXT = {".txt", ".md", ".csv", ".json"}
DOC_EXT = {".docx", ".doc", ".pdf"}

KEYWORDS = {
    "payment": ["付款", "支付", "微信支付", "转账", "交易", "订单", "收据", "发票", "receipt", "payment", "alipay", "wechatpay"],
    "chat": ["聊天", "微信聊天", "wx聊天", "对话", "沟通", "短信", "qq聊天"],
    "contract": ["合同", "协议", "服务协议", "承诺书", "报价单"],
    "administrative": ["投诉", "举报", "复议", "行政", "市场监管", "受理", "答复", "履职", "政府信息公开"],
}


def classify_path(path: Path) -> str:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix == ".eml":
        return "email"
    for category, words in KEYWORDS.items():
        if any(word.lower() in name for word in words):
            return category
    if suffix in IMAGE_EXT:
        return "image"
    if suffix in AUDIO_EXT:
        return "audio"
    if suffix in VIDEO_EXT:
        return "video"
    if suffix in TEXT_EXT or suffix in DOC_EXT:
        return "text"
    return "other"


# Content cues for files whose names say nothing (IMG_0412.jpg, scan.pdf).
# A category wins when at least `min_hits` of its cues appear in the text.
CONTENT_CUES: list[tuple[str, list[str], int]] = [
    ("payment", ["支付成功", "付款成功", "转账成功", "交易成功", "交易单号", "商户单号", "订单号", "收款方", "支付时间", "支付方式"], 2),
    ("administrative", ["市场监督管理", "受理", "答复", "告知书", "投诉举报", "行政复议", "履职", "回执"], 2),
    ("contract", ["甲方", "乙方", "协议", "合同", "签订", "签字", "盖章"], 3),
]

GENERIC_CATEGORIES = {"image", "text", "other"}


def classify_text(text: str) -> str | None:
    """Guess a category from extracted text, or None when nothing stands out."""
    if not text:
        return None
    best: tuple[int, str] | None = None
    for category, cues, min_hits in CONTENT_CUES:
        hits = sum(1 for cue in cues if cue in text)
        if hits >= min_hits and (best is None or hits > best[0]):
            best = (hits, category)
    return best[1] if best else None


def refine_category(category: str, text: str) -> str:
    """Keep a filename-based category unless it is generic and the content is clearer."""
    if category not in GENERIC_CATEGORIES:
        return category
    return classify_text(text) or category


def category_dir(category: str) -> str:
    return CATEGORY_DIRS.get(category, CATEGORY_DIRS["other"])
