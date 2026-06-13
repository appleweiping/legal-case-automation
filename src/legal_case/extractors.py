from __future__ import annotations

import re
import zipfile
from email import policy
from email.parser import BytesParser
from pathlib import Path

from .classifier import AUDIO_EXT, IMAGE_EXT, VIDEO_EXT
from .utils import read_text_best_effort


def extract_text(path: Path, category: str) -> tuple[str, str | None]:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".csv", ".json"}:
        return read_text_best_effort(path), None
    if suffix == ".docx":
        return extract_docx_text(path), None
    if suffix == ".doc":
        return "", "Legacy .doc extraction pending: convert to .docx or run an external document-text extractor."
    if suffix == ".eml":
        return extract_eml_body(path), None
    if suffix == ".pdf":
        return "", "PDF text extraction pending: install PDF extraction backend or submit to OCR/vision pipeline."
    if suffix in IMAGE_EXT:
        return "", "Image OCR/vision pending: requires OPENAI_API_KEY or external OCR."
    if suffix in AUDIO_EXT:
        return "", "Audio transcription pending: requires OPENAI_API_KEY and transcription model."
    if suffix in VIDEO_EXT:
        return "", "Video transcription/summary pending: extract audio then transcribe; key frames need vision model."
    return "", None


def extract_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    parts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml)
    return re.sub(r"\n{3,}", "\n\n", "".join(parts))


def extract_eml_body(path: Path) -> str:
    msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    pieces: list[str] = []
    if msg.get("subject"):
        pieces.append(f"Subject: {msg.get('subject')}")
    if msg.get("from"):
        pieces.append(f"From: {msg.get('from')}")
    if msg.get("to"):
        pieces.append(f"To: {msg.get('to')}")
    if msg.get("date"):
        pieces.append(f"Date: {msg.get('date')}")
    body = msg.get_body(preferencelist=("plain", "html"))
    if body:
        pieces.append(str(body.get_content()))
    return "\n".join(pieces).strip()
