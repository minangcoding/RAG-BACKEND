import os
import tempfile
from datetime import datetime, timezone
from typing import Dict, Any

from app.config import settings
from app.supabase_client import supabase_admin
from app.documents.processor import extract_text, chunk_text, estimate_token_count
from app.ai.providers.factory import get_ai_provider


def update_document_status(
    document_id: str,
    status: str,
    error_message: str | None = None
):
    payload = {
        "status": status,
        "error_message": error_message
    }

    if status == "published":
        payload["processed_at"] = datetime.now(timezone.utc).isoformat()

    supabase_admin.table("documents").update(payload).eq("id", document_id).execute()


def get_document_by_id(document_id: str) -> Dict[str, Any] | None:
    response = (
        supabase_admin
        .table("documents")
        .select("*")
        .eq("id", document_id)
        .single()
        .execute()
    )

    return response.data


def delete_existing_chunks(document_id: str):
    """
    Kalau dokumen diproses ulang, hapus chunks lama dulu.
    """

    supabase_admin.table("document_chunks").delete().eq("document_id", document_id).execute()


def download_document_to_temp(file_path: str, file_name: str) -> str:
    """
    Download file dari Supabase Storage ke temporary file lokal.
    """

    file_bytes = supabase_admin.storage.from_(settings.SUPABASE_BUCKET_NAME).download(file_path)

    suffix = os.path.splitext(file_name)[1]

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_file.write(file_bytes)
    temp_file.close()

    return temp_file.name


def insert_document_chunk(
    document_id: str,
    chunk_index: int,
    content: str,
    embedding: list[float],
    token_count: int
):
    payload = {
        "document_id": document_id,
        "chunk_index": chunk_index,
        "content": content,
        "embedding": embedding,
        "token_count": token_count,
        "metadata": {
            "chunk_index": chunk_index,
            "source": "document_processing"
        }
    }

    supabase_admin.table("document_chunks").insert(payload).execute()


def process_document(document_id: str) -> Dict[str, Any]:
    """
    Main function untuk:
    1. Ambil dokumen
    2. Download file dari storage
    3. Extract text
    4. Chunking
    5. Generate embedding pakai AI provider
    6. Simpan ke document_chunks
    7. Update status published
    """

    temp_file_path = None

    try:
        document = get_document_by_id(document_id)

        if not document:
            raise ValueError("Document not found")

        file_path = document.get("file_path")
        file_name = document.get("file_name")
        file_type = document.get("file_type")

        if not file_path or not file_name or not file_type:
            raise ValueError("Document file information is incomplete")

        update_document_status(document_id, "processing")

        temp_file_path = download_document_to_temp(
            file_path=file_path,
            file_name=file_name
        )

        raw_text = extract_text(
            file_path=temp_file_path,
            file_type=file_type
        )

        cleaned_chunks = chunk_text(
            raw_text,
            chunk_size=900,
            overlap=150
        )

        if not cleaned_chunks:
            raise ValueError(
                "Tidak ada teks yang bisa diekstrak dari dokumen. Jika PDF berupa scan gambar, perlu OCR."
            )

        delete_existing_chunks(document_id)

        ai_provider = get_ai_provider()

        inserted_chunks = 0
        embedding_dimension = None

        for index, chunk in enumerate(cleaned_chunks):
            embedding = ai_provider.generate_embedding(chunk)

            if embedding_dimension is None:
                embedding_dimension = len(embedding)

            if len(embedding) != embedding_dimension:
                raise ValueError("Embedding dimension tidak konsisten.")

            token_count = estimate_token_count(chunk)

            insert_document_chunk(
                document_id=document_id,
                chunk_index=index,
                content=chunk,
                embedding=embedding,
                token_count=token_count
            )

            inserted_chunks += 1

        update_document_status(document_id, "published")

        return {
            "document_id": document_id,
            "status": "published",
            "total_chunks": inserted_chunks,
            "embedding_dimension": embedding_dimension
        }

    except Exception as error:
        update_document_status(
            document_id=document_id,
            status="failed",
            error_message=str(error)
        )

        raise error

    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)