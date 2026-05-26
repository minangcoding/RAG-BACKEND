from fastapi import APIRouter, HTTPException, Depends, status

from app.ai.schemas import TestChatRequest, TestEmbeddingRequest, AIChatRequest
from app.ai.providers.factory import get_ai_provider
from app.ai.rag_service import rag_chat
from app.config import settings
from app.dependencies import get_current_user_profile
from app.supabase_client import supabase_admin


router = APIRouter(
    prefix="/ai",
    tags=["AI"]
)


@router.get("/health")
def ai_health_check():
    try:
        provider = get_ai_provider()
        health = provider.health_check()

        return {
            "success": health.get("status") == "healthy",
            "message": "AI provider health check completed",
            "data": health
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/test-chat")
def test_chat(payload: TestChatRequest):
    try:
        provider = get_ai_provider()

        system_prompt = """
Kamu adalah Kios K, AI Learning Companion berbahasa Indonesia.
Jawab dengan jelas, singkat, dan mudah dipahami.
""".strip()

        answer = provider.generate_chat(
            prompt=payload.prompt,
            system_prompt=system_prompt,
            temperature=0.2
        )

        return {
            "success": True,
            "message": "AI chat test successful",
            "data": {
                "provider": settings.AI_PROVIDER,
                "prompt": payload.prompt,
                "answer": answer
            }
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/test-embedding")
def test_embedding(payload: TestEmbeddingRequest):
    try:
        provider = get_ai_provider()
        embedding = provider.generate_embedding(payload.text)

        return {
            "success": True,
            "message": "AI embedding test successful",
            "data": {
                "provider": settings.AI_PROVIDER,
                "text": payload.text,
                "embedding_dimension": len(embedding),
                "embedding_preview": embedding[:5]
            }
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/chat")
def chat_with_documents(
    payload: AIChatRequest,
    user_context=Depends(get_current_user_profile)
):
    """
    RAG Chat endpoint.
    User bertanya, sistem cari dokumen relevan, lalu AI menjawab berdasarkan dokumen.
    """

    try:
        auth_user = user_context["auth_user"]

        result = rag_chat(
            user_id=auth_user.id,
            session_id=payload.session_id,
            question=payload.question,
            document_id=payload.document_id,
            category_id=payload.category_id,
            match_count=payload.match_count
        )

        return {
            "success": True,
            "message": "AI response generated successfully",
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/sessions")
def get_ai_chat_sessions(
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil daftar session chat milik user login.
    """

    try:
        auth_user = user_context["auth_user"]

        response = (
            supabase_admin
            .table("ai_chat_sessions")
            .select("*")
            .eq("user_id", auth_user.id)
            .order("created_at", desc=True)
            .execute()
        )

        return {
            "success": True,
            "message": "AI chat sessions retrieved successfully",
            "data": response.data
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/sessions/{session_id}/messages")
def get_ai_chat_messages(
    session_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Ambil messages dalam satu session chat.
    """

    try:
        auth_user = user_context["auth_user"]

        session_response = (
            supabase_admin
            .table("ai_chat_sessions")
            .select("*")
            .eq("id", session_id)
            .eq("user_id", auth_user.id)
            .single()
            .execute()
        )

        if not session_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )

        messages_response = (
            supabase_admin
            .table("ai_chat_messages")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at", desc=False)
            .execute()
        )

        return {
            "success": True,
            "message": "AI chat messages retrieved successfully",
            "data": {
                "session": session_response.data,
                "messages": messages_response.data
            }
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.delete("/sessions/{session_id}")
def delete_ai_chat_session(
    session_id: str,
    user_context=Depends(get_current_user_profile)
):
    """
    Hapus session chat user.
    Karena ai_chat_messages pakai on delete cascade,
    messages otomatis ikut terhapus.
    """

    try:
        auth_user = user_context["auth_user"]

        session_response = (
            supabase_admin
            .table("ai_chat_sessions")
            .select("*")
            .eq("id", session_id)
            .eq("user_id", auth_user.id)
            .single()
            .execute()
        )

        if not session_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )

        delete_response = (
            supabase_admin
            .table("ai_chat_sessions")
            .delete()
            .eq("id", session_id)
            .eq("user_id", auth_user.id)
            .execute()
        )

        return {
            "success": True,
            "message": "AI chat session deleted successfully",
            "data": delete_response.data
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )