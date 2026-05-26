"""
Document upload and management API endpoints.
"""

import logging
import time
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, File, HTTPException, UploadFile

from src.japan_tourist.models.document import (
    SearchResponse,
    SearchResult,
    UploadResponse,
    UploadResult,
)
from src.japan_tourist.services.shared import get_processor, get_vector_store
from src.japan_tourist.services.vector_store import RetrievalStrategy

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
    files: Annotated[list[UploadFile], File(description="Files to upload")],
) -> UploadResponse:
    """
    Upload documents and build vector database.

    Supported formats:
    - JSON: Array of attraction objects
    - TXT/MD: Plain text files

    Each file is processed and added to the vector store.
    """
    start_time = time.time()
    processor = get_processor()
    vector_store = get_vector_store()

    results: list[UploadResult] = []
    total_chunks = 0

    for file in files:
        try:
            # Process based on file type
            if file.filename and file.filename.endswith(".json"):
                documents = await processor.process_json_file(file)
            elif file.filename and file.filename.endswith((".txt", ".md")):
                documents = await processor.process_text_file(file)
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file type: {file.filename}",
                )

            # Add to vector store
            chunks_count = await vector_store.add_documents(
                [doc.model_dump() for doc in documents]
            )
            total_chunks += chunks_count

            results.append(
                UploadResult(
                    filename=file.filename or "unknown",
                    document_id=f"doc_{uuid.uuid4().hex[:8]}",
                    chunks_count=chunks_count,
                    status="success",
                )
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error processing file {file.filename}: {e}")
            results.append(
                UploadResult(
                    filename=file.filename or "unknown",
                    document_id="",
                    chunks_count=0,
                    status="error",
                    error=str(e),
                )
            )

    processing_time = (time.time() - start_time) * 1000

    return UploadResponse(
        results=results,
        total_chunks=total_chunks,
        processing_time_ms=processing_time,
    )


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    query: str,
    strategy: RetrievalStrategy = RetrievalStrategy.HYBRID,
    top_k: int = 5,
    filters: dict[str, Any] | None = None,
) -> SearchResponse:
    """
    Search documents in the vector store.

    Args:
        query: Search query
        strategy: Retrieval strategy to use
        top_k: Number of results to return
        filters: Optional metadata filters

    Returns:
        Search results with scores and metadata
    """
    start_time = time.time()
    vector_store = get_vector_store()

    results = await vector_store.search(
        query=query,
        strategy=strategy,
        top_k=top_k,
        filters=filters,
    )

    retrieval_time = (time.time() - start_time) * 1000

    return SearchResponse(
        results=results,
        total=len(results),
        query=query,
        strategy=strategy.value,
        retrieval_time_ms=retrieval_time,
    )


@router.get("/count")
async def get_document_count() -> dict[str, int]:
    """Get total number of documents in the vector store."""
    vector_store = get_vector_store()
    return {"count": vector_store.get_document_count()}


@router.delete("/clear")
async def clear_documents() -> dict[str, str]:
    """Clear all documents from the vector store."""
    vector_store = get_vector_store()
    vector_store.clear()
    return {"status": "cleared"}
