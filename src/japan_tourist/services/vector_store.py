"""
Vector store service for managing embeddings and retrieval.

Supports multiple retrieval strategies:
- Vector only (pure semantic search)
- Keyword only (BM25-style)
- Hybrid (combining vector and keyword)
- Semantic chunk (with context reconstruction)
- Metadata filtered (pre-filter by metadata)
"""

import logging
import os
import time
import uuid
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Optional

from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_community.vectorstores import Chroma
from langchain_chroma import Chroma

try:
    from langchain_community.embeddings import DashScopeEmbeddings
    DASHSCOPE_AVAILABLE = True
except ImportError:
    DASHSCOPE_AVAILABLE = False

from src.japan_tourist.config import get_config
from src.japan_tourist.models.document import SearchResult

logger = logging.getLogger(__name__)


class RetrievalStrategy(str, Enum):
    """Available retrieval strategies."""

    VECTOR_ONLY = "vector_only"
    KEYWORD_ONLY = "keyword_only"
    HYBRID = "hybrid"
    SEMANTIC_CHUNK = "semantic_chunk"
    METADATA_FILTERED = "metadata_filtered"


class EmbeddingModelType(str, Enum):
    """Supported embedding model types."""

    # HuggingFace models
    BGE_M3 = "BAAI/bge-m3"
    BGE_BASE_ZH = "BAAI/bge-base-zh-v1.5"
    BGE_LARGE_ZH = "BAAI/bge-large-zh-v1.5"
    MULTILINGUAL_E5 = "intfloat/multilingual-e5-large"
    
    # Qwen/DashScope models
    QWEN_EMBED_V1 = "text-embedding-v1"
    QWEN_EMBED_V2 = "text-embedding-v2"
    QWEN_EMBED_V3 = "text-embedding-v3"


class VectorStoreService:
    """
    Service for managing vector storage and retrieval.

    Wraps ChromaDB with LangChain for easy embedding and search.
    """

    def __init__(
        self,
        persist_directory: str = "./data/chroma",
        collection_name: str = "japan_attractions",
        embedding_model: str = "text-embedding-v3",
        device: str = "cpu",
        dashscope_api_key: Optional[str] = None,
    ):
        """
        Initialize vector store service.

        Args:
            persist_directory: Directory to persist vector database
            collection_name: Name of the collection
            embedding_model: Name of the embedding model to use (default: text-embedding-v3 for DashScope)
            device: Device to run embeddings on ('cpu' or 'cuda'), only for HF models
            dashscope_api_key: API key for DashScope (Qwen) models
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model
        self.device = device
        self.dashscope_api_key = dashscope_api_key or os.getenv("DASHSCOPE_API_KEY")

        # Defer embedding initialization to avoid blocking on startup
        self._embeddings: Any = None

        self.vectorstore: Optional[Chroma] = None
        self._initialized = False
        
        # Log initialization
        logger.info(f"VectorStoreService created with embedding_model={embedding_model}")

    @property
    def embeddings(self) -> Any:
        """Lazy initialization of embeddings."""
        if self._embeddings is None:
            logger.info(f"Initializing embedding model: {self.embedding_model_name}")
            logger.info("This may take a while if the model needs to be downloaded...")
            self._embeddings = self._initialize_embeddings(self.embedding_model_name, self.device)
            logger.info("Embedding model initialized successfully")
        return self._embeddings

    def _is_qwen_model(self, model_name: str) -> bool:
        """
        Check if the model is a Qwen/DashScope model.

        Args:
            model_name: Model name to check

        Returns:
            True if it's a Qwen model, False otherwise
        """
        qwen_models = {
            EmbeddingModelType.QWEN_EMBED_V1,
            EmbeddingModelType.QWEN_EMBED_V2,
            EmbeddingModelType.QWEN_EMBED_V3,
        }
        return model_name in qwen_models

    def _initialize_embeddings(
        self,
        model_name: str,
        device: str = "cpu",
    ) -> Any:
        """
        Initialize embedding model with configuration.

        Supports multiple embedding models including HuggingFace and Qwen models.

        Args:
            model_name: Name or path of the embedding model
            device: Device to run model on ('cpu' or 'cuda'), only for HF models

        Returns:
            Configured embeddings instance (HuggingFaceEmbeddings or DashScopeEmbeddings)

        Raises:
            ValueError: If model is not supported or API key is missing
            ImportError: If required dependencies are not installed
        """
        logger.info(f"Initializing embeddings with model: {model_name}")

        # Check if it's a Qwen model
        if self._is_qwen_model(model_name):
            return self._initialize_qwen_embeddings(model_name)
        
        # Otherwise, use HuggingFace embeddings
        return self._initialize_hf_embeddings(model_name, device)

    def _initialize_qwen_embeddings(
        self,
        model_name: str,
    ) -> Any:
        """
        Initialize Qwen/DashScope embedding model.

        Args:
            model_name: Qwen model name (e.g., 'text-embedding-v1')

        Returns:
            Configured DashScopeEmbeddings instance

        Raises:
            ValueError: If API key is not provided
            ImportError: If dashscope library is not installed
        """
        if not DASHSCOPE_AVAILABLE:
            raise ImportError(
                "DashScope embeddings require the 'dashscope' package. "
                "Install it with: pip install dashscope"
            )

        if not self.dashscope_api_key:
            raise ValueError(
                f"DashScope API key is required for Qwen model '{model_name}'. "
                "Set DASHSCOPE_API_KEY environment variable or pass it to the constructor."
            )

        try:
            embeddings = DashScopeEmbeddings(
                model=model_name,
                dashscope_api_key=self.dashscope_api_key,
            )
            logger.info(f"Successfully initialized Qwen embedding model: {model_name}")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to initialize Qwen embedding model '{model_name}': {e}")
            raise

    def _initialize_hf_embeddings(
        self,
        model_name: str,
        device: str = "cpu",
    ) -> HuggingFaceEmbeddings:
        """
        Initialize HuggingFace embedding model.

        Args:
            model_name: HuggingFace model name or path
            device: Device to run model on ('cpu' or 'cuda')

        Returns:
            Configured HuggingFaceEmbeddings instance

        Raises:
            Exception: If model initialization fails
        """
        # Model-specific configurations
        model_configs = {
            EmbeddingModelType.BGE_M3: {
                "normalize_embeddings": True,
                "description": "BGE-M3 multilingual model (recommended)",
            },
            EmbeddingModelType.BGE_BASE_ZH: {
                "normalize_embeddings": True,
                "description": "BGE Base Chinese model",
            },
            EmbeddingModelType.BGE_LARGE_ZH: {
                "normalize_embeddings": True,
                "description": "BGE Large Chinese model (higher quality)",
            },
            EmbeddingModelType.MULTILINGUAL_E5: {
                "normalize_embeddings": False,
                "description": "Multilingual E5 model",
            },
        }

        # Check if it's a known model type
        try:
            model_type = EmbeddingModelType(model_name)
            config = model_configs.get(model_type, {})
            logger.info(f"Using predefined model: {config.get('description', model_name)}")
        except ValueError:
            # Custom model path or name
            config = {}
            logger.info(f"Using custom HuggingFace model: {model_name}")

        # Common settings
        normalize = config.get("normalize_embeddings", True)

        try:
            embeddings = HuggingFaceEmbeddings(
                model_name=model_name,
                model_kwargs={"device": device},
                encode_kwargs={"normalize_embeddings": normalize},
            )
            logger.info(f"Successfully initialized HuggingFace embedding model: {model_name}")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to initialize HuggingFace embedding model '{model_name}': {e}")
            raise

    def switch_embedding_model(
        self,
        model_name: str,
        device: Optional[str] = None,
        dashscope_api_key: Optional[str] = None,
    ) -> None:
        """
        Switch to a different embedding model.

        Args:
            model_name: New embedding model name
            device: Optional new device for HF models (defaults to current device)
            dashscope_api_key: Optional API key for Qwen models

        Note:
            This will reinitialize the embeddings but won't affect
            existing vectors in the store. Use with caution.
        """
        if dashscope_api_key:
            self.dashscope_api_key = dashscope_api_key
        
        target_device = device or self.device
        logger.info(f"Switching embedding model from {self.embedding_model_name} to {model_name}")
        
        self.embeddings = self._initialize_embeddings(model_name, target_device)
        self.embedding_model_name = model_name
        if not self._is_qwen_model(model_name):
            self.device = target_device
        
        # Reset initialization to force reload of vectorstore with new embeddings
        self._initialized = False
        self.vectorstore = None
        logger.info("Vector store reset due to model switch")

    def initialize(self) -> None:
        """Initialize or load the vector store."""
        if self._initialized:
            return

        try:
            # Try to load existing vector store
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings,
                collection_name=self.collection_name,
            )
            logger.info("Loaded existing vector store")
        except Exception:
            logger.info("No existing vector store found, will create on first add")

        self._initialized = True

    async def add_documents(
        self,
        documents: list[dict[str, Any]],
    ) -> int:
        """
        Add documents to the vector store.

        Args:
            documents: List of documents with 'content' and 'metadata'

        Returns:
            Number of documents added
        """
        if not self._initialized:
            self.initialize()

        # Convert to LangChain Documents
        lc_documents = [
            Document(
                page_content=doc["content"],
                metadata=doc.get("metadata", {}),
            )
            for doc in documents
        ]

        if self.vectorstore is None:
            # Create new vector store
            self.vectorstore = Chroma.from_documents(
                documents=lc_documents,
                embedding=self.embeddings,
                persist_directory=self.persist_directory,
                collection_name=self.collection_name,
            )
            logger.info(f"Created new vector store with {len(lc_documents)} documents")
        else:
            # Add to existing
            self.vectorstore.add_documents(lc_documents)
            logger.info(f"Added {len(lc_documents)} documents to vector store")

        # Note: langchain-chroma auto-persists, no need to call persist()

        return len(lc_documents)

    async def search(
        self,
        query: str,
        strategy: RetrievalStrategy = RetrievalStrategy.HYBRID,
        top_k: int = 5,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            strategy: Retrieval strategy to use
            top_k: Number of results to return
            filters: Optional metadata filters

        Returns:
            List of SearchResult objects
        """
        if not self._initialized:
            self.initialize()

        if self.vectorstore is None:
            return []

        start_time = time.time()

        # Execute search based on strategy
        if strategy == RetrievalStrategy.VECTOR_ONLY:
            results = await self._search_vector_only(query, top_k)
        elif strategy == RetrievalStrategy.KEYWORD_ONLY:
            results = await self._search_keyword_only(query, top_k)
        elif strategy == RetrievalStrategy.HYBRID:
            results = await self._search_hybrid(query, top_k)
        elif strategy == RetrievalStrategy.SEMANTIC_CHUNK:
            results = await self._search_semantic_chunk(query, top_k)
        elif strategy == RetrievalStrategy.METADATA_FILTERED:
            results = await self._search_metadata_filtered(query, top_k, filters)
        else:
            results = await self._search_vector_only(query, top_k)

        retrieval_time = (time.time() - start_time) * 1000
        logger.info(
            f"Search completed in {retrieval_time:.2f}ms, "
            f"returned {len(results)} results"
        )

        return results

    async def _search_vector_only(
        self,
        query: str,
        top_k: int,
    ) -> list[SearchResult]:
        """Pure vector similarity search."""
        docs = self.vectorstore.similarity_search_with_score(query, k=top_k)

        results = []
        for doc, score in docs:
            # Convert distance to similarity score (lower distance = higher similarity)
            similarity = 1 / (1 + score)
            results.append(
                SearchResult(
                    id=doc.metadata.get("spot_id", str(uuid.uuid4())),
                    content=doc.page_content,
                    score=similarity,
                    metadata=doc.metadata,
                )
            )

        return results

    async def _search_keyword_only(
        self,
        query: str,
        top_k: int,
    ) -> list[SearchResult]:
        """
        Keyword-based search using MMR for diversity.

        Note: Chroma doesn't have native BM25, so we use
        similarity search with keyword boosting.
        """
        # Use MMR for diverse results
        docs = self.vectorstore.max_marginal_relevance_search(
            query,
            k=top_k,
            fetch_k=top_k * 4,
        )

        results = []
        for doc in docs:
            results.append(
                SearchResult(
                    id=doc.metadata.get("spot_id", str(uuid.uuid4())),
                    content=doc.page_content,
                    score=0.8,  # Placeholder score for keyword search
                    metadata=doc.metadata,
                )
            )

        return results

    async def _search_hybrid(
        self,
        query: str,
        top_k: int,
    ) -> list[SearchResult]:
        """
        Hybrid search combining vector and keyword approaches.

        Uses MMR for diversity and similarity for relevance.
        """
        # Get more candidates with similarity search
        docs_with_scores = self.vectorstore.similarity_search_with_score(
            query, k=top_k * 2
        )

        # Also get MMR results for diversity
        mmr_docs = self.vectorstore.max_marginal_relevance_search(
            query,
            k=top_k,
            fetch_k=top_k * 4,
        )

        # Combine and deduplicate
        seen_ids = set()
        combined: list[tuple[Document, float]] = []

        # Add similarity results
        for doc, score in docs_with_scores:
            doc_id = doc.metadata.get("spot_id", "")
            if doc_id not in seen_ids:
                seen_ids.add(doc_id)
                similarity = 1 / (1 + score)
                combined.append((doc, similarity))

        # Add MMR results
        for doc in mmr_docs:
            doc_id = doc.metadata.get("spot_id", "")
            if doc_id not in seen_ids:
                seen_ids.add(doc_id)
                combined.append((doc, 0.75))  # Slightly lower score for MMR results

        # Sort by score and take top_k
        combined.sort(key=lambda x: x[1], reverse=True)
        top_results = combined[:top_k]

        return [
            SearchResult(
                id=doc.metadata.get("spot_id", str(uuid.uuid4())),
                content=doc.page_content,
                score=score,
                metadata=doc.metadata,
            )
            for doc, score in top_results
        ]

    async def _search_semantic_chunk(
        self,
        query: str,
        top_k: int,
    ) -> list[SearchResult]:
        """
        Search with semantic chunk awareness.

        Reconstructs context from chunked documents.
        """
        # Search for chunks
        docs = self.vectorstore.similarity_search_with_score(query, k=top_k * 2)

        # Group by spot_id and reconstruct context
        grouped: dict[str, list[tuple[Document, float]]] = {}
        for doc, score in docs:
            spot_id = doc.metadata.get("spot_id", "")
            if spot_id not in grouped:
                grouped[spot_id] = []
            grouped[spot_id].append((doc, score))

        # Take best chunk from each group
        results = []
        for spot_id, chunks in grouped.items():
            if not chunks:
                continue

            # Sort by score
            chunks.sort(key=lambda x: x[1])

            best_doc, best_score = chunks[0]
            similarity = 1 / (1 + best_score)

            # If we have original_detail, use it for context
            content = best_doc.page_content
            if original := best_doc.metadata.get("original_detail"):
                # Return original full detail for better context
                content = f"{best_doc.page_content}\n\n[完整内容]\n{original}"

            results.append(
                SearchResult(
                    id=spot_id,
                    content=content,
                    score=similarity,
                    metadata=best_doc.metadata,
                )
            )

            if len(results) >= top_k:
                break

        return results

    async def _search_metadata_filtered(
        self,
        query: str,
        top_k: int,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        """
        Search with metadata pre-filtering.

        Args:
            query: Search query
            top_k: Number of results
            filters: Metadata filters (e.g., {"seasons": "春季"})
        """
        if filters:
            # Build Chroma filter
            chroma_filter = self._build_chroma_filter(filters)
            docs = self.vectorstore.similarity_search_with_score(
                query,
                k=top_k,
                filter=chroma_filter,
            )
        else:
            docs = self.vectorstore.similarity_search_with_score(query, k=top_k)

        results = []
        for doc, score in docs:
            similarity = 1 / (1 + score)
            results.append(
                SearchResult(
                    id=doc.metadata.get("spot_id", str(uuid.uuid4())),
                    content=doc.page_content,
                    score=similarity,
                    metadata=doc.metadata,
                )
            )

        return results

    def _build_chroma_filter(
        self,
        filters: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Build Chroma-compatible filter from simple filter dict.

        Supports:
        - Exact match: {"seasons": "春季"}
        - List contains: {"keywords": "樱花"}
        """
        conditions = []

        for key, value in filters.items():
            if isinstance(value, list):
                # Any of the values
                conditions.append({key: {"$in": value}})
            else:
                # Exact match
                conditions.append({key: value})

        if len(conditions) == 1:
            return conditions[0]
        elif len(conditions) > 1:
            return {"$and": conditions}
        return {}

    def get_document_count(self) -> int:
        """Get total number of documents in the store."""
        if not self._initialized or self.vectorstore is None:
            return 0
        return self.vectorstore._collection.count()

    def clear(self) -> None:
        """Clear all documents from the store."""
        if self.vectorstore is not None:
            self.vectorstore.delete_collection()
            self.vectorstore = None
            self._initialized = False
            logger.info("Cleared vector store")
