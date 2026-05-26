"""
Document processor for handling file uploads and text chunking.

Implements the chunking strategy discussed:
1. Summary documents (stored separately)
2. Detail documents (chunked if too long)
3. Context prefix for all chunks
"""

import json
import logging
import re
import uuid
from typing import Any

from fastapi import HTTPException, UploadFile

from src.japan_tourist.models.document import (
    AttractionInput,
    ContentType,
    DocumentMetadata,
    VectorDocument,
)

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Processes uploaded documents for vector storage.

    Handles JSON files containing attraction data and implements
    semantic-aware text chunking.
    """

    def __init__(
        self,
        chunk_size: int = 400,
        overlap: int = 50,
        min_chunk_size: int = 100,
    ):
        """
        Initialize document processor.

        Args:
            chunk_size: Maximum characters per chunk
            overlap: Character overlap between chunks
            min_chunk_size: Minimum chunk size to avoid tiny fragments
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_chunk_size = min_chunk_size

    async def process_json_file(self, file: UploadFile) -> list[VectorDocument]:
        """
        Process an uploaded JSON file.

        Args:
            file: Uploaded file object

        Returns:
            List of VectorDocument objects ready for embedding

        Raises:
            HTTPException: If file is invalid or cannot be parsed
        """
        # Read file content
        content = await file.read()

        # Parse JSON
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid JSON format: {str(e)}",
            )

        # Normalize to list format
        if isinstance(data, dict):
            data = [data]
        elif not isinstance(data, list):
            raise HTTPException(
                status_code=400,
                detail="JSON must be an object or array of objects",
            )

        # Process each attraction
        documents: list[VectorDocument] = []
        for idx, item in enumerate(data):
            try:
                # Validate required fields
                if not item.get("name") or not item.get("detail"):
                    logger.warning(f"Skipping item {idx}: missing required fields")
                    continue

                # Parse and validate
                attraction = AttractionInput(**item)

                # Process single attraction
                attraction_docs = self._process_attraction(attraction)
                documents.extend(attraction_docs)

            except Exception as e:
                logger.error(f"Error processing item {idx}: {e}")
                continue

        logger.info(
            f"Processed {len(data)} items from {file.filename}, "
            f"generated {len(documents)} documents"
        )
        return documents

    async def process_text_file(self, file: UploadFile) -> list[VectorDocument]:
        """
        Process a plain text or markdown file.

        Args:
            file: Uploaded file object

        Returns:
            List of VectorDocument objects
        """
        content = await file.read()
        text = content.decode("utf-8")

        # Generate document ID
        doc_id = f"doc_{uuid.uuid4().hex[:8]}"

        # Split into chunks
        chunks = self._split_text_semantic(text)

        documents: list[VectorDocument] = []
        for i, chunk in enumerate(chunks):
            metadata = DocumentMetadata(
                spot_id=doc_id,
                name=file.filename or "unknown",
                content_type=ContentType.DETAIL_CHUNK,
                chunk_index=i,
                total_chunks=len(chunks),
            )
            documents.append(
                VectorDocument(content=chunk, metadata=metadata.to_dict())
            )

        return documents

    def _process_attraction(self, attraction: AttractionInput) -> list[VectorDocument]:
        """
        Process a single attraction into vector documents.

        Implements the chunking strategy:
        1. Create summary document
        2. Create detail document(s) - chunked if necessary

        Args:
            attraction: Validated attraction input

        Returns:
            List of VectorDocument objects
        """
        documents: list[VectorDocument] = []

        # Generate unique ID
        spot_id = attraction.spot_id or f"spot_{uuid.uuid4().hex[:8]}"
        name = attraction.name

        # Base metadata shared by all documents
        base_metadata = DocumentMetadata(
            spot_id=spot_id,
            name=name,
            address=attraction.address,
            keywords=attraction.keywords,
            seasons=attraction.seasons,
            nearby=attraction.nearby,
        )

        # === Document 1: Summary ===
        summary = attraction.summary or attraction.detail[:100] + "..."
        if summary:
            summary_metadata = base_metadata.model_copy()
            summary_metadata.content_type = ContentType.SUMMARY

            documents.append(
                VectorDocument(
                    content=f"【{name}】{summary}",
                    metadata=summary_metadata.to_dict(),
                )
            )

        # === Document 2: Detail ===
        detail = attraction.detail
        if detail:
            if len(detail) > self.chunk_size:
                # Long document: split into chunks
                chunks = self._split_text_semantic(detail, name)

                for i, chunk in enumerate(chunks):
                    chunk_metadata = base_metadata.model_copy()
                    chunk_metadata.content_type = ContentType.DETAIL_CHUNK
                    chunk_metadata.chunk_index = i
                    chunk_metadata.total_chunks = len(chunks)
                    chunk_metadata.original_detail = detail  # Keep full context

                    documents.append(
                        VectorDocument(content=chunk, metadata=chunk_metadata.to_dict())
                    )
            else:
                # Short document: store as-is
                detail_metadata = base_metadata.model_copy()
                detail_metadata.content_type = ContentType.DETAIL

                documents.append(
                    VectorDocument(
                        content=f"【{name}】{detail}",
                        metadata=detail_metadata.to_dict(),
                    )
                )

        return documents

    def _split_text_semantic(
        self,
        text: str,
        context_prefix: str = "",
    ) -> list[str]:
        """
        Split text into semantic chunks.

        Strategy:
        1. Try paragraph-based splitting first
        2. Fall back to sentence-based for long paragraphs
        3. Add context prefix to each chunk

        Args:
            text: Text to split
            context_prefix: Optional prefix (e.g., attraction name)

        Returns:
            List of text chunks
        """
        if len(text) <= self.chunk_size:
            prefix = f"【{context_prefix}】" if context_prefix else ""
            return [f"{prefix}{text}"]

        chunks: list[str] = []

        # Split by paragraphs (double newlines or single newlines)
        paragraphs = re.split(r"\n\s*\n|\n(?=[^\n])", text)

        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # If paragraph itself is too long, split by sentences
            if len(para) > self.chunk_size:
                # First, save current chunk if not empty
                if current_chunk:
                    chunks.append(self._format_chunk(current_chunk, context_prefix))
                    current_chunk = ""

                # Split long paragraph by sentences
                sentences = self._split_sentences(para)
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) < self.chunk_size:
                        current_chunk += sentence
                    else:
                        if current_chunk:
                            chunks.append(
                                self._format_chunk(current_chunk, context_prefix)
                            )
                        current_chunk = sentence
            else:
                # Normal paragraph
                if len(current_chunk) + len(para) + 2 < self.chunk_size:
                    current_chunk += ("\n\n" if current_chunk else "") + para
                else:
                    if current_chunk:
                        chunks.append(self._format_chunk(current_chunk, context_prefix))
                    current_chunk = para

        # Don't forget the last chunk
        if current_chunk:
            chunks.append(self._format_chunk(current_chunk, context_prefix))

        # Merge tiny chunks
        chunks = self._merge_tiny_chunks(chunks, context_prefix)

        return chunks

    def _split_sentences(self, text: str) -> list[str]:
        """
        Split text into sentences.

        Handles Chinese, Japanese, and English punctuation.
        """
        # Pattern for sentence boundaries
        pattern = r"(?<=[。！？.!?])\s*"
        sentences = re.split(pattern, text)
        return [s.strip() for s in sentences if s.strip()]

    def _format_chunk(self, text: str, context_prefix: str) -> str:
        """Add context prefix to chunk."""
        if context_prefix:
            return f"【{context_prefix}】{text}"
        return text

    def _merge_tiny_chunks(
        self,
        chunks: list[str],
        context_prefix: str,
    ) -> list[str]:
        """Merge chunks that are too small."""
        if not chunks:
            return chunks

        merged: list[str] = []
        current = ""

        for chunk in chunks:
            # Remove prefix for length calculation
            clean_chunk = chunk.replace(f"【{context_prefix}】", "")

            if len(clean_chunk) < self.min_chunk_size and current:
                # Merge with previous
                current = current.rstrip() + "\n\n" + chunk.lstrip()
            else:
                if current:
                    merged.append(current)
                current = chunk

        if current:
            merged.append(current)

        return merged
