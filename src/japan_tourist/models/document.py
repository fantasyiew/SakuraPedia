"""
Document models for vector store operations.

Defines models for document processing, chunking, and storage.
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ContentType(str, Enum):
    """Type of document content."""

    SUMMARY = "summary"
    DETAIL = "detail"
    DETAIL_CHUNK = "detail_chunk"


class AttractionInput(BaseModel):
    """
    Input model for a single attraction from JSON file.

    Matches the structure of tokyo_scenic spot.json.
    """

    name: str = Field(..., description="Attraction name")
    address: str = Field(default="", description="Physical address")
    detail: str = Field(..., description="Detailed description")
    summary: Optional[str] = Field(default=None, description="Brief summary")
    keywords: list[str] = Field(default_factory=list, description="Keywords/tags")
    seasons: str = Field(default="全年适宜", description="Best seasons to visit")
    nearby: list[str] = Field(default_factory=list, description="Nearby attractions")
    spot_id: Optional[str] = Field(default=None, description="Unique identifier")


class VectorDocument(BaseModel):
    """
    Document ready for vector storage.

    Contains content and metadata for embedding and retrieval.
    """

    content: str = Field(..., description="Text content to be embedded")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Metadata for filtering and context"
    )


class DocumentMetadata(BaseModel):
    """Metadata structure for vector documents."""

    spot_id: str
    name: str
    address: str = ""
    keywords: list[str] = Field(default_factory=list)
    seasons: str = "全年适宜"
    nearby: list[str] = Field(default_factory=list)
    content_type: ContentType = ContentType.DETAIL
    chunk_index: Optional[int] = None
    total_chunks: Optional[int] = None
    original_detail: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for vector store.
        
        Note: Chroma doesn't accept empty lists in metadata, so we filter them out.
        """
        data = self.model_dump(exclude_none=True)
        # Convert enum to string
        data["content_type"] = self.content_type.value
        
        # Filter out empty lists (Chroma doesn't accept them)
        data = {
            k: v for k, v in data.items() 
            if not (isinstance(v, list) and len(v) == 0)
        }
        
        return data


class UploadResult(BaseModel):
    """Result of a single file upload."""

    filename: str
    document_id: str
    chunks_count: int
    status: str = "success"
    error: Optional[str] = None


class UploadResponse(BaseModel):
    """Response for document upload endpoint."""

    results: list[UploadResult]
    total_chunks: int
    processing_time_ms: float


class SearchResult(BaseModel):
    """Single search result from vector store."""

    id: str
    content: str
    score: float
    metadata: dict[str, Any]


class SearchResponse(BaseModel):
    """Response for search endpoint."""

    results: list[SearchResult]
    total: int
    query: str
    strategy: str
    retrieval_time_ms: float


class RankedSearchResult(BaseModel):
    """Search result with original and reranked ranking information."""

    result: SearchResult
    original_rank: int
    reranked_rank: int
    original_score: float
    reranked_score: float


class RerankResult(BaseModel):
    """Complete reranking result with before/after comparison."""

    query: str
    original_results: list[RankedSearchResult]
    reranked_results: list[RankedSearchResult]
    top_k: int
    original_count: int
    rerank_model: str
    rerank_time_ms: float
