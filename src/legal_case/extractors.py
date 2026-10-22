from __future__ import annotations

import logging
import re
import zipfile
from dataclasses import dataclass
from email import policy
from email.parser import BytesParser
from pathlib import Path

from . import ocr
from .classifier import AUDIO_EXT, IMAGE_EXT, VIDEO_EXT
from .utils import read_text_best_effort

LOGGER = logging.getLogger(__name__)

OCR_INSTALL_HINT = '安装 OCR 依赖后重新运行：pip install "legal-case-automation[ocr]"'
# A PDF page with fewer extractable characters than this is treated as a scan.
MIN_TEXT_CHARS_PER_PAGE = 20


@dataclass(frozen=True)
class Extraction:
    text: str = ""
    pending: str | None = None
    method: str = "none"  # text | docx | eml | pdf_text | ocr | none


def extract_text(path: Path, category: str = "", use_ocr: bool = True) -> Extraction:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".csv", ".json"}:
        return Extraction(read_text_best_effort(path), method="text")
    if suffix == ".docx":
        return Extraction(extract_docx_text(path), method="docx")
    if suffix == ".doc":
        return Extraction(pending="旧版 .doc 文件未提取：请另存为 .docx 后重新运行，或人工录入。")
    if suffix == ".eml":
        return Extraction(extract_eml_body(path), method="eml")
    if suffix == ".pdf":
        return _extract_pdf(path, use_ocr)
    if suffix in IMAGE_EXT:
        return _extract_image(path, use_ocr)
    if suffix in AUDIO_EXT:
        return Extraction(pending="录音未转写：请人工整理通话内容，或用转写工具生成文字稿后放入材料目录。")
    if suffix in VIDEO_EXT:
        return Extraction(pending="视频未处理：请人工记录关键画面和对话，必要时截取关键帧作为图片证据。")
    return Extraction()


def _extract_image(path: Path, use_ocr: bool) -> Extraction:
    if not use_ocr:
        return Extraction(pending="图片未识别：本次运行关闭了 OCR，请人工核对图片内容。")
    try:
        text = ocr.ocr_image(path)
    except ocr.OcrUnavailable:
        return Extraction(pending=f"图片未识别：{OCR_INSTALL_HINT}，或人工录入图片中的文字。")
    except Exception as exc:  # a corrupt image must not stop the whole case
        LOGGER.warning("OCR failed for %s: %s", path.name, exc)
        return Extraction(pending=f"图片识别失败（{type(exc).__name__}）：请人工核对图片内容。")
    if not text.strip():
        return Extraction(pending="图片中未识别到文字：如为商品照片等纯图像证据，请人工补充说明。", method="ocr")
    return Extraction(text, method="ocr")


def _extract_pdf(path: Path, use_ocr: bool) -> Extraction:
    page_count = 0
    text = ""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        text = "\n\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()
    except Exception as exc:
        LOGGER.warning("PDF text extraction failed for %s: %s", path.name, exc)

    if text and len(re.sub(r"\s", "", text)) >= MIN_TEXT_CHARS_PER_PAGE * max(page_count, 1) * 0.5:
        return Extraction(text, method="pdf_text")

    # Little or no text layer: most likely a scan or a photo saved as PDF.
    if not use_ocr:
        return Extraction(text, pending="PDF 为扫描件且本次运行关闭了 OCR，请人工核对内容。", method="pdf_text" if text else "none")
    try:
        ocr_text = ocr.ocr_pdf(path)
    except ocr.OcrUnavailable:
        return Extraction(text, pending=f"PDF 为扫描件，未识别：{OCR_INSTALL_HINT}，或人工录入。", method="pdf_text" if text else "none")
    except Exception as exc:
        LOGGER.warning("PDF OCR failed for %s: %s", path.name, exc)
        return Extraction(text, pending=f"PDF 识别失败（{type(exc).__name__}）：请人工核对内容。")
    if not ocr_text.strip():
        return Extraction(text, pending="PDF 中未识别到文字，请人工核对内容。", method="ocr")
    return Extraction(ocr_text, method="ocr")


def extract_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    parts = re.findall(r"<w:t[^>]*>(.*?)</w:t>|(\n)", xml)
    text = "".join(a or b for a, b in parts)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_eml_body(path: Path) -> str:
    msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    pieces: list[str] = []
    for header, label in (("subject", "Subject"), ("from", "From"), ("to", "To"), ("date", "Date")):
        if msg.get(header):
            pieces.append(f"{label}: {msg.get(header)}")
    body = msg.get_body(preferencelist=("plain", "html"))
    if body:
        pieces.append(str(body.get_content()))
    return "\n".join(pieces).strip()
