from pydantic import BaseModel, Field
from typing import Optional, List, Any


class TestChatRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        description="Prompt atau pertanyaan untuk AI"
    )


class TestEmbeddingRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        description="Text yang akan diubah menjadi embedding"
    )


class AIChatRequest(BaseModel):
    session_id: Optional[str] = Field(
        default=None,
        description="Session chat ID. Jika kosong, backend akan membuat session baru."
    )
    question: str = Field(
        ...,
        min_length=1,
        description="Pertanyaan user untuk RAG chat"
    )
    document_id: Optional[str] = Field(
        default=None,
        description="Filter ke dokumen tertentu, opsional"
    )
    category_id: Optional[str] = Field(
        default=None,
        description="Filter ke kategori dokumen tertentu, opsional"
    )
    match_count: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Jumlah chunk relevan yang diambil"
    )


class AIChatSource(BaseModel):
    document_id: str
    document_title: str
    chunk_id: str
    chunk_index: int
    similarity: float
    content_preview: str


class AIChatResponseData(BaseModel):
    session_id: str
    answer: str
    sources: List[AIChatSource]