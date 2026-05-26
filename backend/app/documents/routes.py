from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from typing import Optional
from app.documents.service import process_document
from app.config import settings
from app.supabase_client import supabase_admin
from app.dependencies import get_current_user_profile, require_roles
from app.documents.utils import validate_document_file, generate_storage_path


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


UPLOAD_ALLOWED_ROLES = ["super_admin", "admin", "knowledge_manager"]


@router.get("")
def get_documents(user_context=Depends(get_current_user_profile)):
    """
    Ambil list dokumen.
    Untuk MVP, semua role login bisa lihat list dokumen.
    """

    try:
        response = (
            supabase_admin
            .table("documents")
            .select(
                """
                id,
                title,
                description,
                file_name,
                file_type,
                file_size,
                file_path,
                category_id,
                status,
                uploaded_by,
                created_at,
                updated_at,
                document_categories (
                    id,
                    name
                )
                """
            )
            .order("created_at", desc=True)
            .execute()
        )

        return {
            "success": True,
            "message": "Documents retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/upload")
async def upload_document(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    category_id: Optional[str] = Form(None),
    file: UploadFile = File(...),
    user_context=Depends(require_roles(UPLOAD_ALLOWED_ROLES))
):
    """
    Upload dokumen ke Supabase Storage,
    lalu simpan metadata ke table documents.

    Status dokumen dibuat 'processing'.
    Proses extract text + embedding akan dibuat di Step 8.
    """

    try:
        auth_user = user_context["auth_user"]

        original_filename = file.filename

        if not original_filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File name is required"
            )

        file_extension = validate_document_file(original_filename)

        file_content = await file.read()
        file_size = len(file_content)

        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty"
            )

        max_file_size = 20 * 1024 * 1024  # 20 MB

        if file_size > max_file_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File size too large. Maximum size is 20 MB."
            )

        storage_path = generate_storage_path(
            user_id=auth_user.id,
            filename=original_filename
        )

        content_type = file.content_type or "application/octet-stream"

        # Upload file ke Supabase Storage private bucket
        supabase_admin.storage.from_(settings.SUPABASE_BUCKET_NAME).upload(
            path=storage_path,
            file=file_content,
            file_options={
                "content-type": content_type,
                "upsert": "false"
            }
        )

        # Simpan metadata ke table documents
        insert_payload = {
            "title": title,
            "description": description,
            "file_path": storage_path,
            "file_name": original_filename,
            "file_type": file_extension.replace(".", ""),
            "file_size": file_size,
            "category_id": category_id,
            "status": "processing",
            "uploaded_by": auth_user.id
        }

        document_response = (
            supabase_admin
            .table("documents")
            .insert(insert_payload)
            .execute()
        )

        document = document_response.data[0] if document_response.data else None

        return {
            "success": True,
            "message": "Document uploaded successfully",
            "data": document
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/{document_id}/chunks")
def get_document_chunks(
    document_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil chunks dari dokumen.
    Berguna untuk debugging hasil processing.
    """

    try:
        response = (
            supabase_admin
            .table("document_chunks")
            .select("id, document_id, chunk_index, content, token_count, metadata, created_at")
            .eq("document_id", document_id)
            .order("chunk_index", desc=False)
            .execute()
        )

        return {
            "success": True,
            "message": "Document chunks retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/{document_id}")
def get_document_detail(
    document_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil detail dokumen berdasarkan ID.
    """

    try:
        response = (
            supabase_admin
            .table("documents")
            .select(
                """
                id,
                title,
                description,
                file_name,
                file_type,
                file_size,
                file_path,
                category_id,
                status,
                uploaded_by,
                processed_at,
                error_message,
                created_at,
                updated_at,
                document_categories (
                    id,
                    name
                )
                """
            )
            .eq("id", document_id)
            .single()
            .execute()
        )

        document = response.data

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        return {
            "success": True,
            "message": "Document retrieved successfully",
            "data": document
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    user_context=Depends(require_roles(UPLOAD_ALLOWED_ROLES))
):
    """
    Hapus dokumen dari database dan storage.
    Role yang boleh: super_admin, admin, knowledge_manager.
    """

    try:
        # Ambil dokumen dulu untuk mendapatkan file_path
        document_response = (
            supabase_admin
            .table("documents")
            .select("*")
            .eq("id", document_id)
            .single()
            .execute()
        )

        document = document_response.data

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        file_path = document.get("file_path")

        # Hapus file dari storage jika ada
        if file_path:
            try:
                supabase_admin.storage.from_(settings.SUPABASE_BUCKET_NAME).remove(
                    [file_path]
                )
            except Exception:
                # Kalau file storage gagal dihapus, database tetap lanjut dihapus.
                # Nanti bisa kita rapikan dengan logging.
                pass

        # Hapus row dari documents
        delete_response = (
            supabase_admin
            .table("documents")
            .delete()
            .eq("id", document_id)
            .execute()
        )

        return {
            "success": True,
            "message": "Document deleted successfully",
            "data": delete_response.data
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/{document_id}/process")
def process_uploaded_document(
    document_id: str,
    user_context=Depends(require_roles(UPLOAD_ALLOWED_ROLES))
):
    """
    Process dokumen:
    - Download dari Supabase Storage
    - Extract text
    - Chunking
    - Generate embedding pakai Ollama
    - Simpan ke document_chunks
    - Update status menjadi published
    """

    try:
        result = process_document(document_id)

        return {
            "success": True,
            "message": "Document processed successfully",
            "data": result
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )