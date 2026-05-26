from pathlib import Path
from typing import List
from pypdf import PdfReader
from docx import Document


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text dari file PDF.
    Catatan:
    - PDF hasil scan gambar kemungkinan tidak terbaca.
    - OCR akan kita jadikan fitur lanjutan.
    """

    reader = PdfReader(file_path)
    texts = []

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            texts.append(page_text)

    return "\n".join(texts)


def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text dari file DOCX.
    """

    doc = Document(file_path)
    texts = []

    for paragraph in doc.paragraphs:
        if paragraph.text and paragraph.text.strip():
            texts.append(paragraph.text.strip())

    return "\n".join(texts)


def extract_text_from_txt(file_path: str) -> str:
    """
    Extract text dari file TXT.
    """

    encodings = ["utf-8", "latin-1", "cp1252"]

    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding) as file:
                return file.read()
        except UnicodeDecodeError:
            continue

    raise ValueError("TXT file encoding tidak bisa dibaca.")


def extract_text(file_path: str, file_type: str) -> str:
    """
    Routing extract text berdasarkan file type.
    """

    file_type = file_type.lower().replace(".", "")

    if file_type == "pdf":
        return extract_text_from_pdf(file_path)

    if file_type == "docx":
        return extract_text_from_docx(file_path)

    if file_type == "txt":
        return extract_text_from_txt(file_path)

    raise ValueError(f"Unsupported file type: {file_type}")


def clean_text(text: str) -> str:
    """
    Membersihkan text hasil extract.
    """

    if not text:
        return ""

    lines = text.splitlines()
    cleaned_lines = []

    for line in lines:
        line = line.strip()
        if line:
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def chunk_text(
    text: str,
    chunk_size: int = 1200,
    overlap: int = 200
) -> List[str]:
    """
    Pecah text menjadi chunks.

    Untuk MVP, kita pakai character-based chunking.
    Nanti bisa ditingkatkan menjadi token-based chunking.
    """

    text = clean_text(text)

    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def estimate_token_count(text: str) -> int:
    """
    Estimasi kasar token count.
    Umumnya 1 token kira-kira 4 karakter dalam bahasa Inggris.
    Untuk bahasa Indonesia, ini cukup untuk MVP.
    """

    if not text:
        return 0

    return max(1, len(text) // 4)