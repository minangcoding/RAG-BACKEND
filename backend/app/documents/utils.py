import re
from uuid import uuid4
from pathlib import Path


ALLOWED_FILE_EXTENSIONS = [".pdf", ".docx", ".txt"]


def sanitize_filename(filename: str) -> str:
    """
    Membersihkan nama file agar aman untuk storage path.
    """

    filename = filename.strip().replace(" ", "_")
    filename = re.sub(r"[^a-zA-Z0-9_.-]", "", filename)

    return filename


def validate_document_file(filename: str):
    """
    Validasi extension file.
    """

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_FILE_EXTENSIONS:
        raise ValueError(
            "File type not allowed. Only PDF, DOCX, and TXT are supported."
        )

    return extension


def generate_storage_path(user_id: str, filename: str) -> str:
    """
    Generate path file di Supabase Storage.
    Contoh:
    documents/user-id/uuid-nama-file.pdf
    """

    safe_filename = sanitize_filename(filename)
    unique_id = str(uuid4())

    return f"{user_id}/{unique_id}-{safe_filename}"