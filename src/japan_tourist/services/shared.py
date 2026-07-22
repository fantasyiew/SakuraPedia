"""
Shared service instances for the application.

Provides singleton instances for services that need to be shared
across different API routers.
"""

import logging

from src.japan_tourist.config import get_config
from src.japan_tourist.processors.document_processor import DocumentProcessor
from src.japan_tourist.services.elasticsearch_service import ElasticsearchService
from src.japan_tourist.services.metadata_filter import MetadataFilterService
from src.japan_tourist.services.ragas_evaluation import RagasEvaluator
from src.japan_tourist.services.rerank import RerankService
from src.japan_tourist.services.vector_store import VectorStoreService

logger = logging.getLogger(__name__)

# Shared service instances
_vector_store: VectorStoreService | None = None
_processor: DocumentProcessor | None = None
_reranker: RerankService | None = None
_ragas_evaluator: RagasEvaluator | None = None
_es_service: ElasticsearchService | None = None
_mf_service: MetadataFilterService | None = None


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
        logger.info(
            "This may take a while if the model needs to be downloaded for the first time..."
        )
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


def get_elasticsearch_service() -> ElasticsearchService:
    """
    Get the shared Elasticsearch service instance.

    Creates the instance on first call and reuses it for all subsequent calls.
    The client initializes lazily on first search or index operation.
    """
    global _es_service
    if _es_service is None:
        config = get_config()
        logger.info("Creating shared ElasticsearchService instance...")
        _es_service = ElasticsearchService(
            host=config.retriever.es_host,
            index_name=config.retriever.es_index_name,
        )
        # Lazy init — actual ping/index happens on first use
        logger.info(
            f"ElasticsearchService created (host={config.retriever.es_host}, "
            f"index={config.retriever.es_index_name})"
        )
    return _es_service


def get_metadata_filter_service() -> MetadataFilterService:
    """
    Get the shared metadata filter service instance (LLM-powered).

    Creates the instance on first call and reuses it for all subsequent calls.
    The LLM client initializes lazily on first extract call.
    """
    global _mf_service
    if _mf_service is None:
        config = get_config()
        logger.info("Creating shared MetadataFilterService instance...")
        _mf_service = MetadataFilterService(
            model=config.evaluation.ragas_llm,
        )
        _mf_service.initialize()
        logger.info("MetadataFilterService created")
    return _mf_service
