"""
Reranking service for improving search result quality.

Supports dual-mode operation:
- DashScope cloud API (gte-rerank) when DASHSCOPE_API_KEY is available
- Local CrossEncoder (BAAI/bge-reranker-v2-m3) as fallback
"""

import asyncio
import logging
import os
import time
from typing import Optional

from src.japan_tourist.models.document import RankedSearchResult, RerankResult, SearchResult

logger = logging.getLogger(__name__)


class RerankService:
    """Reranking service with dual-mode support (DashScope cloud / local CrossEncoder)."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-v2-m3",
        dashscope_model: str = "gte-rerank",
        candidate_multiplier: int = 3,
        max_candidate_length: int = 300,
    ):
        self.model_name = model_name
        self.dashscope_model = dashscope_model
        self.candidate_multiplier = candidate_multiplier
        self.max_candidate_length = max_candidate_length
        self._local_model: Optional[object] = None
        self._mode: str = "unknown"
        self._initialized: bool = False

    def initialize(self) -> None:
        """Detect available reranking mode based on environment."""
        api_key = os.getenv("DASHSCOPE_API_KEY")

        if api_key:
            self._mode = "dashscope"
            logger.info(f"RerankService: using DashScope cloud mode (model={self.dashscope_model})")
        else:
            self._mode = "local"
            logger.info(f"RerankService: using local CrossEncoder mode (model={self.model_name})")
            logger.info("Local model will be loaded on first rerank call (lazy loading)")

        self._initialized = True

    @property
    def mode(self) -> str:
        """Current reranking mode: 'dashscope' or 'local'."""
        return self._mode

    @property
    def active_model_name(self) -> str:
        """Name of the currently active reranking model."""
        if self._mode == "dashscope":
            return self.dashscope_model
        return self.model_name

    def _load_local_model(self):
        """Lazy-load the local CrossEncoder model on first use."""
        if self._local_model is not None:
            return self._local_model

        logger.info(f"Loading local CrossEncoder model: {self.model_name}")
        logger.info("This may take a while if downloading for the first time...")

        from sentence_transformers import CrossEncoder

        self._local_model = CrossEncoder(self.model_name)
        logger.info(f"CrossEncoder model loaded successfully: {self.model_name}")
        return self._local_model

    async def rerank(
        self,
        query: str,
        results: list[SearchResult],
        top_k: int = 5,
    ) -> "RerankResult":
        """
        Rerank search results and return comparison data.

        Runs the synchronous rerank logic in a thread pool to avoid blocking the event loop.
        """
        if not self._initialized:
            self.initialize()

        if not results:
            return RerankResult(
                query=query,
                original_results=[],
                reranked_results=[],
                top_k=top_k,
                original_count=0,
                rerank_model=self.active_model_name,
                rerank_time_ms=0,
            )

        return await asyncio.to_thread(self._rerank_sync, query, results, top_k)

    def _rerank_sync(
        self,
        query: str,
        results: list[SearchResult],
        top_k: int,
    ) -> "RerankResult":
        """Synchronous rerank logic, called via asyncio.to_thread."""
        try:
            start_time = time.time()

            documents = [r.content[:self.max_candidate_length] for r in results]

            if self._mode == "dashscope":
                scores = self._rerank_dashscope(query, documents)
            else:
                scores = self._rerank_local(query, documents)

            rerank_time_ms = (time.time() - start_time) * 1000

            original_results = [
                RankedSearchResult(
                    result=r,
                    original_rank=i,
                    reranked_rank=-1,
                    original_score=r.score,
                    reranked_score=0.0,
                )
                for i, r in enumerate(results)
            ]

            indexed_scores = list(enumerate(scores))
            indexed_scores.sort(key=lambda x: x[1], reverse=True)

            reranked_results = []
            for reranked_rank, (original_index, reranked_score) in enumerate(indexed_scores):
                orig = original_results[original_index]
                reranked_results.append(
                    RankedSearchResult(
                        result=orig.result,
                        original_rank=orig.original_rank,
                        reranked_rank=reranked_rank,
                        original_score=orig.original_score,
                        reranked_score=reranked_score,
                    )
                )

            for reranked_rank, (original_index, _) in enumerate(indexed_scores):
                original_results[original_index].reranked_rank = reranked_rank

            return RerankResult(
                query=query,
                original_results=original_results,
                reranked_results=reranked_results,
                top_k=top_k,
                original_count=len(results),
                rerank_model=self.active_model_name,
                rerank_time_ms=rerank_time_ms,
            )
        except Exception as e:
            logger.error(f"Rerank failed entirely: {e}, returning original results")
            fallback_results = [
                RankedSearchResult(
                    result=r,
                    original_rank=i,
                    reranked_rank=i,
                    original_score=r.score,
                    reranked_score=r.score,
                )
                for i, r in enumerate(results)
            ]
            return RerankResult(
                query=query,
                original_results=fallback_results,
                reranked_results=fallback_results,
                top_k=top_k,
                original_count=len(results),
                rerank_model=f"{self.active_model_name} (fallback)",
                rerank_time_ms=0,
            )

    def _rerank_local(self, query: str, documents: list[str]) -> list[float]:
        """
        Rerank using local CrossEncoder model.

        Returns a list of relevance scores for each document.
        """
        model = self._load_local_model()
        pairs = [(query, doc) for doc in documents]
        scores = model.predict(pairs).tolist()
        logger.info(f"Local rerank completed: {len(documents)} documents scored")
        return scores

    def _rerank_dashscope(self, query: str, documents: list[str]) -> list[float]:
        """
        Rerank using DashScope cloud API (gte-rerank).

        Returns a list of relevance scores for each document.
        """
        import dashscope
        from dashscope import TextReRank

        api_key = os.getenv("DASHSCOPE_API_KEY")
        dashscope.api_key = api_key

        resp = TextReRank.call(
            model=self.dashscope_model,
            query=query,
            documents=documents,
            top_n=len(documents),
        )

        if resp.status_code != 200:
            logger.warning(f"DashScope rerank failed (status={resp.status_code}, code={getattr(resp, 'code', 'N/A')}, message={getattr(resp, 'message', 'N/A')}), falling back to local mode")
            self._mode = "local"
            return self._rerank_local(query, documents)

        scores = [0.0] * len(documents)
        for item in resp.output.get("results", []):
            doc_index = item.get("index", 0)
            relevance_score = item.get("relevance_score", 0.0)
            scores[doc_index] = relevance_score

        logger.info(f"DashScope rerank completed: {len(documents)} documents scored")
        return scores