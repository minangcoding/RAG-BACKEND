from typing import Any, Dict, List, Optional
from app.supabase_client import supabase_admin
from app.ai.providers.factory import get_ai_provider


RAG_SYSTEM_PROMPT = """
Kamu adalah Kios K, AI Learning Companion dan Knowledge Hub Assistant.

Kamu HARUS menjawab hanya dari konteks dokumen yang diberikan.

Aturan wajib:
1. Jangan memakai pengetahuan umum jika tidak ada di konteks.
2. Jangan menambahkan informasi yang tidak tertulis di konteks.
3. Jika jawaban tidak ditemukan, jawab persis:
   "Informasi tersebut tidak ditemukan di dokumen yang tersedia."
4. Jawab dalam Bahasa Indonesia.
5. Sertakan nama dokumen sumber jika tersedia.
6. Jangan menyebut bahwa kamu adalah model AI.
""".strip()


def create_chat_session(user_id: str, question: str) -> str:
    """
    Membuat session chat baru.
    Title dibuat dari potongan pertanyaan user.
    """

    title = question.strip()

    if len(title) > 80:
        title = title[:80] + "..."

    response = (
        supabase_admin
        .table("ai_chat_sessions")
        .insert({
            "user_id": user_id,
            "title": title
        })
        .execute()
    )

    data = response.data

    if not data:
        raise RuntimeError("Failed to create chat session")

    return data[0]["id"]


def get_chat_session(session_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    """
    Ambil session chat milik user.
    """

    response = (
        supabase_admin
        .table("ai_chat_sessions")
        .select("*")
        .eq("id", session_id)
        .eq("user_id", user_id)
        .single()
        .execute()
    )

    return response.data


def save_chat_message(
    session_id: str,
    user_id: str,
    role: str,
    content: str,
    sources: Optional[List[Dict[str, Any]]] = None
):
    """
    Simpan message ke ai_chat_messages.
    """

    payload = {
        "session_id": session_id,
        "user_id": user_id,
        "role": role,
        "content": content,
        "sources": sources or []
    }

    supabase_admin.table("ai_chat_messages").insert(payload).execute()


def search_relevant_chunks(
    query_embedding: List[float],
    match_count: int = 5,
    document_id: Optional[str] = None,
    category_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Memanggil Supabase SQL function match_document_chunks.
    """

    response = (
        supabase_admin
        .rpc(
            "match_document_chunks",
            {
                "query_embedding": query_embedding,
                "match_count": match_count,
                "filter_document_id": document_id,
                "filter_category_id": category_id
            }
        )
        .execute()
    )

    return response.data or []


def build_context_from_chunks(chunks: List[Dict[str, Any]]) -> str:
    """
    Susun context dokumen untuk dikirim ke model chat.
    """

    if not chunks:
        return ""

    context_parts = []

    for index, chunk in enumerate(chunks, start=1):
        document_title = chunk.get("document_title", "Unknown Document")
        chunk_index = chunk.get("chunk_index")
        content = chunk.get("content", "")

        context_parts.append(
            f"""
[Sumber {index}]
Document: {document_title}
Chunk Index: {chunk_index}
Content:
{content}
""".strip()
        )

    return "\n\n---\n\n".join(context_parts)


def build_rag_prompt(question: str, context: str) -> str:
    """
    Prompt final untuk Ollama chat model.
    """

    return f"""
Konteks dokumen:
{context}

Pertanyaan user:
{question}

Jawab pertanyaan user berdasarkan konteks dokumen di atas.
""".strip()


def format_sources(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Format sources untuk response API dan disimpan di chat history.
    """

    sources = []

    for chunk in chunks:
        content = chunk.get("content", "")
        preview = content[:250] + "..." if len(content) > 250 else content

        sources.append({
            "chunk_id": chunk.get("id"),
            "document_id": chunk.get("document_id"),
            "document_title": chunk.get("document_title"),
            "chunk_index": chunk.get("chunk_index"),
            "similarity": chunk.get("similarity"),
            "content_preview": preview
        })

    return sources


def rag_chat(
    user_id: str,
    question: str,
    session_id: Optional[str] = None,
    document_id: Optional[str] = None,
    category_id: Optional[str] = None,
    match_count: int = 5
) -> Dict[str, Any]:
    """
    Main RAG chat flow:
    1. Buat/validasi session
    2. Simpan message user
    3. Generate embedding pertanyaan
    4. Search chunks relevan
    5. Generate answer dari Ollama
    6. Simpan message assistant
    7. Return answer + sources
    """

    ai_provider = get_ai_provider()

    if session_id:
        existing_session = get_chat_session(session_id, user_id)
        if not existing_session:
            raise ValueError("Chat session not found or does not belong to current user")
    else:
        session_id = create_chat_session(user_id, question)

    save_chat_message(
        session_id=session_id,
        user_id=user_id,
        role="user",
        content=question
    )

    query_embedding = ai_provider.generate_embedding(question)

    chunks = search_relevant_chunks(
        query_embedding=query_embedding,
        match_count=match_count,
        document_id=document_id,
        category_id=category_id
    )

    sources = format_sources(chunks)

    if not chunks:
        answer = "Informasi tersebut tidak ditemukan di dokumen yang tersedia."

        save_chat_message(
            session_id=session_id,
            user_id=user_id,
            role="assistant",
            content=answer,
            sources=sources
        )

        return {
            "session_id": session_id,
            "answer": answer,
            "sources": sources
        }

    context = build_context_from_chunks(chunks)
    prompt = build_rag_prompt(question, context)

    answer = ai_provider.generate_chat(
        prompt=prompt,
        system_prompt=RAG_SYSTEM_PROMPT,
        temperature=0.2
    )

    if not answer:
        answer = "Maaf, AI tidak menghasilkan jawaban. Silakan coba lagi."

    save_chat_message(
        session_id=session_id,
        user_id=user_id,
        role="assistant",
        content=answer,
        sources=sources
    )

    return {
        "session_id": session_id,
        "answer": answer,
        "sources": sources
    }