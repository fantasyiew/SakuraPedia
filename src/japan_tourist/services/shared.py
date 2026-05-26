"""
Shared service instances for the application.

Provides singleton instances for services that need to be shared
across different API routers.
"""

import logging
from typing import Optional

from src.japan_tourist.config import get_config
from src.japan_tourist.processors.document_processor import DocumentProcessor
from src.japan_tourist.services.ragas_evaluation import RagasEvaluator
from src.japan_tourist.services.rerank import RerankService
from src.japan_tourist.services.vector_store import VectorStoreService

logger = logging.getLogger(__name__)

# Shared service instances
_vector_store: Optional[VectorStoreService] = None
_processor: Optional[DocumentProcessor] = None
_reranker: Optional[RerankService] = None
_ragas_evaluator: Optional[RagasEvaluator] = None


def get_vector_store() -> VectorStoreService:
    """
    Get the shared vector store service instance.

    Creates the instance on first call and reuses it for all subsequent calls.
    This ensures all API routers share the same vector store.
    """
    global _vector_store
    if _vector_store is None:
        config = get_config()
        logger.info("Creating shared VectorStoreService instance...")
        logger.info(f"Using embedding model: {config.retriever.embedding_model}")
        logger.info("This may take a while if the model needs to be downloaded for the first time...")
        try:
            _vector_store = VectorStoreService(
                persist_directory="./data/chroma",
                collection_name=config.retriever.collection_name,
                embedding_model=config.retriever.embedding_model,
            )
            _vector_store.initialize()
            logger.info("VectorStoreService initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize VectorStoreService: {e}")
            raise
    return _vector_store


def get_processor() -> DocumentProcessor:
    """
    Get the shared document processor instance.

    Creates the instance on first call and reuses it for all subsequent calls.
    """
    global _processor
    if _processor is None:
        logger.info("Creating shared DocumentProcessor instance")
        _processor = DocumentProcessor(chunk_size=400, overlap=50)
    return _processor


def get_reranker() -> RerankService:
    """
    Get the shared reranking service instance.

    Creates the instance on first call and reuses it for all subsequent calls.
    """
    global _reranker
    if _reranker is None:
        config = get_config()
        logger.info("Creating shared RerankService instance...")
        _reranker = RerankService(
            model_name=config.reranker.model_name,
            dashscope_model=config.reranker.dashscope_model,
            candidate_multiplier=config.reranker.candidate_multiplier,
            max_candidate_length=config.reranker.max_candidate_length,
        )
        _reranker.initialize()
        logger.info(f"RerankService initialized (mode={_reranker.mode})")
    return _reranker


def get_ragas_evaluator() -> RagasEvaluator:
    """
    Get the shared RAGAS evaluation service instance.

    Creates the instance on first call and reuses it for all subsequent calls.
    The evaluator initializes lazily on first evaluation call.
    """
    global _ragas_evaluator
    if _ragas_evaluator is None:
        config = get_config()
        logger.info("Creating shared RagasEvaluator instance...")
        _ragas_evaluator = RagasEvaluator(
            llm_model=config.evaluation.ragas_llm,
            active_metrics=config.evaluation.ragas_metrics,
        )
        logger.info("RagasEvaluator created (will initialize on first evaluate call)")
    return _ragas_evaluator
