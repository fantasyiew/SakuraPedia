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
from enum import Enum
from typing import Any

# from langchain_community.vectorstores import Chroma
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

try:
    from langchain_community.embeddings import DashScopeEmbeddings

    DASHSCOPE_AVAILABLE = True
except ImportError:
    DASHSCOPE_AVAILABLE = False

from src.japan_tourist.config import FusionMethod, get_config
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
        dashscope_api_key: str | None = None,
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

        self.vectorstore: Chroma | None = None
        self._initialized = False
        self._last_applied_filters: dict | None = None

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
        device: str | None = None,
        dashscope_api_key: str | None = None,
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

        # Also index to Elasticsearch (non-blocking; failure is logged, not raised)
        try:
            from src.japan_tourist.services.shared import get_elasticsearch_service

            es = get_elasticsearch_service()
            es_count = await es.index_documents(documents)
            if es_count > 0:
                logger.info(f"Indexed {es_count} documents to Elasticsearch")
        except Exception as e:
            logger.warning(f"Failed to index documents to Elasticsearch: {e}")

        return len(lc_documents)

    async def search(
        self,
        query: str,
        strategy: RetrievalStrategy = RetrievalStrategy.HYBRID,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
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
            applied_filters = filters
            if not applied_filters:
                try:
                    from src.japan_tourist.services.shared import get_metadata_filter_service

                    mf = get_metadata_filter_service()
                    extracted = await mf.extract(query)
                    if not extracted.is_empty():
                        # Pass raw dict — _build_chroma_filter handles conversion
                        applied_filters = extracted.model_dump(exclude_none=True)
                        self._last_applied_filters = applied_filters
                        logger.info(
                            f"Auto-extracted metadata filters: {self._last_applied_filters}"
                        )
                except Exception as e:
                    logger.warning(f"Auto-extract metadata filter failed: {e}")
            results = await self._search_metadata_filtered(query, top_k, applied_filters)
        else:
            results = await self._search_vector_only(query, top_k)

        retrieval_time = (time.time() - start_time) * 1000
        logger.info(f"Search completed in {retrieval_time:.2f}ms, returned {len(results)} results")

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
        Keyword-based search using Elasticsearch BM25.

        Falls back to Chroma MMR (diversity mode) if ES is unavailable.
        """
        try:
            from src.japan_tourist.services.shared import get_elasticsearch_service

            es = get_elasticsearch_service()
            return await es.search_keyword(query, top_k)
        except Exception as e:
            logger.warning(f"ES keyword search failed, falling back to MMR: {e}")
            return await self._search_keyword_only_fallback(query, top_k)

    async def _search_keyword_only_fallback(
        self,
        query: str,
        top_k: int,
    ) -> list[SearchResult]:
        """Fallback: Chroma MMR for diverse keyword-like results when ES is down."""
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
                    score=0.8,
                    metadata=doc.metadata,
                )
            )
        return results

    @staticmethod
    def _fuse_rrf(
        vector_results: list[SearchResult],
        keyword_results: list[SearchResult],
        k: int = 60,
    ) -> list[tuple[str, float]]:
        """
        Reciprocal Rank Fusion of two ranked result lists.

        Formula: RRF_score(d) = sum_over_lists 1/(k + rank_i(d))

        Handles ties (same score = same rank) and documents appearing in
        only one of the two lists.
        """
        if not vector_results and not keyword_results:
            return []
        if not vector_results:
            return [
                (r.id, round(1.0 / (k + rank), 6))
                for rank, r in enumerate(keyword_results, start=1)
            ]
        if not keyword_results:
            return [
                (r.id, round(1.0 / (k + rank), 6))
                for rank, r in enumerate(vector_results, start=1)
            ]

        def _build_rank_map(results: list[SearchResult]) -> dict[str, int]:
            """Map spot_id -> rank (1-indexed), tied scores share same rank."""
            if not results:
                return {}
            rank_map: dict[str, int] = {}
            current_rank = 1
            prev_score = None
            same_rank_count = 0
            for r in results:
                if prev_score is not None and r.score != prev_score:
                    current_rank += same_rank_count
                    same_rank_count = 0
                rank_map[r.id] = current_rank
                same_rank_count += 1
                prev_score = r.score
            return rank_map

        vector_ranks = _build_rank_map(vector_results)
        keyword_ranks = _build_rank_map(keyword_results)
        all_ids = set(vector_ranks.keys()) | set(keyword_ranks.keys())

        fusion_scores: dict[str, float] = {}
        for doc_id in all_ids:
            score = 0.0
            if doc_id in vector_ranks:
                score += 1.0 / (k + vector_ranks[doc_id])
            if doc_id in keyword_ranks:
                score += 1.0 / (k + keyword_ranks[doc_id])
            fusion_scores[doc_id] = round(score, 6)

        return sorted(fusion_scores.items(), key=lambda x: x[1], reverse=True)

    @staticmethod
    def _fuse_linear_weighted(
        vector_results: list[SearchResult],
        keyword_results: list[tuple[SearchResult, float]],
        weight_semantic: float,
        weight_keyword: float,
    ) -> list[tuple[str, float]]:
        """
        Linear weighted score fusion.

        score_map[id] = w_semantic * vector_score + w_keyword * bm25_score
        """
        score_map: dict[str, float] = {}

        for r in vector_results:
            score_map[r.id] = score_map.get(r.id, 0) + weight_semantic * r.score

        for r, bm25_score in keyword_results:
            score_map[r.id] = score_map.get(r.id, 0) + weight_keyword * bm25_score

        return sorted(score_map.items(), key=lambda x: x[1], reverse=True)

    async def _search_hybrid(
        self,
        query: str,
        top_k: int,
    ) -> list[SearchResult]:
        """
        Hybrid search combining Chroma vector similarity and Elasticsearch BM25.

        Fusion method is controlled by config.retriever.fusion_method:
          - RRF (default): Reciprocal Rank Fusion
          - LINEAR_WEIGHTED: Weighted sum of normalized scores

        Falls back to vector-only if ES is down.
        """
        cfg = get_config()
        candidate_k = top_k * cfg.retriever.hybrid_candidate_multiplier

        # Run Chroma vector search (always available)
        vector_task = self._search_vector_only(query, candidate_k)

        # Run ES BM25 keyword search (may fail)
        keyword_results: list[tuple[SearchResult, float]] = []
        es_ok = True
        try:
            from src.japan_tourist.services.shared import get_elasticsearch_service

            es = get_elasticsearch_service()
            keyword_results = await es.search_keyword_scored(query, candidate_k)
        except Exception as e:
            logger.warning(f"ES hybrid search failed, falling back to vector-only: {e}")
            es_ok = False

        vector_results = await vector_task

        if not es_ok or not keyword_results:
            return await self._search_hybrid_fallback(query, top_k, vector_results)

        # Select and execute fusion method
        fusion_method = cfg.retriever.fusion_method

        if fusion_method == FusionMethod.RRF:
            keyword_only = [r for r, _ in keyword_results]
            fused = self._fuse_rrf(vector_results, keyword_only, k=cfg.retriever.rrf_k)
        else:  # FusionMethod.LINEAR_WEIGHTED
            fused = self._fuse_linear_weighted(
                vector_results,
                keyword_results,
                cfg.retriever.hybrid_weights_semantic,
                cfg.retriever.hybrid_weights_keyword,
            )

        # Build result lookup for content and metadata
        result_map: dict[str, SearchResult] = {}
        for r in vector_results:
            result_map[r.id] = r
        for r, _ in keyword_results:
            if r.id not in result_map:
                result_map[r.id] = r

        return [
            SearchResult(
                id=sid,
                content=result_map[sid].content,
                score=round(score, 4),
                metadata=result_map[sid].metadata,
            )
            for sid, score in fused[:top_k]
        ]

    async def _search_hybrid_fallback(
        self,
        query: str,
        top_k: int,
        vector_results: list[SearchResult],
    ) -> list[SearchResult]:
        """
        Fallback hybrid: return top-k vector results when ES is unavailable.

        With RRF or linear fusion of a single list, the ranking is monotonic —
        the original vector result order is preserved. Simply returning the top-k
        vector results is the correct fallback for both fusion methods.
        """
        if not vector_results:
            return []
        return sorted(vector_results, key=lambda r: r.score, reverse=True)[:top_k]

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
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """
        Search with metadata pre-filtering.

        Args:
            query: Search query
            top_k: Number of results
            filters: Metadata filters (e.g., {"seasons": "春季"})
        """
        if filters:
            # Pass through if already in Chroma format ($and/$or at top-level),
            # otherwise build from raw key-value format
            if "$and" in filters or "$or" in filters:
                chroma_filter = filters
            else:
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

        Conditions are split into two groups:
        - Location group (name, address): uses $contains for partial match
        - Attribute group (keywords, seasons, nearby): existing behavior

        Groups are $or-ed internally, then $or-ed between groups.
        """
        LOCATION_KEYS = {"name", "address"}

        location_conds: list[dict] = []
        attr_conds: list[dict] = []

        for key, value in filters.items():
            if isinstance(value, list):
                if len(value) == 1:
                    cond = {key: {"$contains": value[0]}}
                else:
                    cond = {"$or": [{key: {"$contains": v}} for v in value]}  # type: ignore[dict-item]
                (attr_conds if key == "keywords" else location_conds).append(cond)
            elif key in LOCATION_KEYS:
                location_conds.append({key: {"$contains": value}})
            else:
                attr_conds.append({key: value})

        groups: list[dict] = []
        if location_conds:
            groups.append({"$or": location_conds} if len(location_conds) > 1 else location_conds[0])
        if attr_conds:
            groups.append({"$or": attr_conds} if len(attr_conds) > 1 else attr_conds[0])

        if not groups:
            return {}
        if len(groups) == 1:
            return groups[0]
        return {"$or": groups}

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
