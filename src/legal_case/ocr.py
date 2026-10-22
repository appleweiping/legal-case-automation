"""Local OCR for screenshots and scanned PDFs.

OCR is optional. It needs the ``ocr`` extra::

    pip install "legal-case-automation[ocr]"

which pulls in RapidOCR (PaddleOCR models exported to ONNX, run with
onnxruntime) and pypdfium2 for rendering PDF pages. Everything runs on the
local machine; no image leaves it. When the extra is missing, callers get
``OcrUnavailable`` and turn the file into a pending manual task instead.
"""

from __future__ import annotations

import importlib.util
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)

# Rendering scale for PDF pages (1.0 = 72 dpi). 2.5 is about 180 dpi, which is
# enough for body text on a phone scan without making OCR crawl.
PDF_RENDER_SCALE = 2.5
MAX_PDF_PAGES = 30


class OcrUnavailable(RuntimeError):
    """Raised when the optional OCR dependencies are not installed."""


@lru_cache(maxsize=1)
def _engine() -> Any:
    try:
        from rapidocr import RapidOCR
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise OcrUnavailable('OCR is not installed. Run: pip install "legal-case-automation[ocr]"') from exc
    # RapidOCR logs every model it loads at INFO level; keep the CLI quiet.
    try:
        return RapidOCR(params={"Global.log_level": "warning"})
    except Exception:  # older releases take no params
        return RapidOCR()


def ocr_available() -> bool:
    # find_spec avoids importing onnxruntime/OpenCV just to answer the question.
    return importlib.util.find_spec("rapidocr") is not None


def ocr_image(image: Path | Any) -> str:
    """Return the text found in an image file (or a numpy/PIL image), one visual row per line."""
    result = _engine()(str(image) if isinstance(image, Path) else image)
    boxes = getattr(result, "boxes", None)
    texts = getattr(result, "txts", None)
    if boxes is None or not texts:
        return ""
    return _join_rows(list(boxes), list(texts))


def ocr_pdf(path: Path, max_pages: int = MAX_PDF_PAGES) -> str:
    """Render each page of a (scanned) PDF and OCR it."""
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise OcrUnavailable('PDF rendering is not installed. Run: pip install "legal-case-automation[ocr]"') from exc
    _engine()  # fail early with OcrUnavailable before rendering anything
    pdf = pdfium.PdfDocument(str(path))
    pages: list[str] = []
    try:
        for index in range(min(len(pdf), max_pages)):
            bitmap = pdf[index].render(scale=PDF_RENDER_SCALE)
            text = ocr_image(bitmap.to_numpy())
            if text:
                pages.append(f"[第{index + 1}页]\n{text}")
        if len(pdf) > max_pages:
            pages.append(f"[其余 {len(pdf) - max_pages} 页未识别，超过单个文件 {max_pages} 页的上限]")
    finally:
        pdf.close()
    return "\n\n".join(pages)


def _join_rows(boxes: list[Any], texts: list[str]) -> str:
    """Group OCR fragments that sit on the same visual line.

    A payment screenshot reads "收款方 ... 某某公司" as two fragments at the same
    height; joining them keeps the label next to its value.
    """
    items = []
    for box, text in zip(boxes, texts):
        ys = [float(point[1]) for point in box]
        xs = [float(point[0]) for point in box]
        items.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys), min(xs), text.strip()))
    items.sort(key=lambda item: (item[0], item[2]))

    rows: list[list[tuple[float, float, float, str]]] = []
    for item in items:
        if rows:
            last = rows[-1]
            centre = sum(i[0] for i in last) / len(last)
            height = max(i[1] for i in last)
            if abs(item[0] - centre) < max(height, item[1]) * 0.5:
                last.append(item)
                continue
        rows.append([item])
    return "\n".join(" ".join(i[3] for i in sorted(row, key=lambda i: i[2]) if i[3]) for row in rows).strip()
