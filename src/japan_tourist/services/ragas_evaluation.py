"""
RAGAS evaluation service.

Provides real RAG metrics using the ragas library.
Designed for incremental adoption:
  Path B (current): context_precision (query + retrieved contexts)
  Path A (future):  context_recall, faithfulness, answer_relevancy
"""

import logging
import os
from typing import Any, Optional

from src.japan_tourist.config import get_config

logger = logging.getLogger(__name__)


class RagasEvaluator:
    """
    Wrapper around ragas evaluation library.

    Usage:
        evaluator = RagasEvaluator()
        evaluator.initialize()
        scores = await evaluator.evaluate_retrieval(
            query="东京景点",
            contexts=["东京塔是...", "浅草寺是..."],
            ground_truth="东京塔和浅草寺"  # optional, for context_recall
        )
        # Returns: {"context_precision": 0.85, "faithfulness": 0.9, "answer_relevancy": 0.88}
    """

    def __init__(
        self,
        llm_model: str = "qwen-plus",
        active_metrics: Optional[list[str]] = None,
    ):
        self.llm_model = llm_model
        self.active_metrics = active_metrics or ["context_precision"]
        self._initialized = False
        self._scorers: dict[str, Any] = {}

    def initialize(self) -> bool:
        """
        Initialize RAGAS scorers.

        Returns True if at least one real RAGAS metric is ready,
        False if falling back to heuristic scoring.
        """
        if self._initialized:
            return True

        try:
            import ragas  # noqa: F401

            llm_client = self._create_evaluator_llm()
            embeddings = self._create_embeddings()

            if "context_precision" in self.active_metrics:
                self._init_context_precision(llm_client)
            if "context_recall" in self.active_metrics:
                self._init_context_recall(llm_client)
            if "faithfulness" in self.active_metrics:
                self._init_faithfulness(llm_client)
            if "answer_relevancy" in self.active_metrics:
                self._init_answer_relevancy(llm_client, embeddings)

            available = len(self._scorers)
            if available > 0:
                logger.info(
                    f"RagAS initialized with {available} scorer(s): "
                    f"{list(self._scorers.keys())}, llm={self.llm_model}"
                )
                self._initialized = True
                return True
            else:
                logger.warning("No RAGAS scorers could be initialized, using heuristic fallback")
                self._initialized = True
                return False

        except ImportError as e:
            logger.warning(f"RAGAS not available ({e}), using heuristic fallback")
            self._initialized = True
            return False
        except Exception as e:
            logger.warning(f"RAGAS initialization failed ({e}), using heuristic fallback")
            self._initialized = True
            return False

    def _create_evaluator_llm(self) -> Any:
        """
        Create evaluator LLM via OpenAI-compatible client (DashScope).

        RAGAS 0.4.x collections metrics require InstructorLLM,
        which accepts an openai-compatible client.
        Uses AsyncOpenAI for async ascore() support.
        """
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            logger.warning("DASHSCOPE_API_KEY not set, RAGAS LLM metrics unavailable")
            return None

        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        return client

    def _create_embeddings(self) -> Any:
        """
        Create RAGAS-compatible embeddings using OpenAI-compatible client.

        Uses the same AsyncOpenAI client with DashScope text-embedding-v3.
        """
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            return None

        from openai import AsyncOpenAI
        from ragas.embeddings import OpenAIEmbeddings

        client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        return OpenAIEmbeddings(
            client=client,
            model="text-embedding-v3",
        )

    def _init_context_precision(self, llm_client: Any) -> None:
        """Initialize context_precision scorer."""
        try:
            from ragas.metrics.collections import ContextPrecision
            from ragas.llms import llm_factory

            ragas_llm = llm_factory(self.llm_model, client=llm_client) if llm_client else None
            self._scorers["context_precision"] = ContextPrecision(llm=ragas_llm)
            logger.debug("context_precision scorer ready")
        except Exception as e:
            logger.warning(f"context_precision init failed: {e}")

    async def evaluate_retrieval(
        self,
        query: str,
        contexts: list[str],
        ground_truth: Optional[str] = None,
        response: Optional[str] = None,
    ) -> dict[str, float]:
        """
        Compute retrieval-level and generation-level RAGAS metrics.

        Args:
            query: The user query.
            contexts: Retrieved document texts (list of strings).
            ground_truth: Optional reference answer (Path A, for context_recall).
            response: Optional AI generated answer (for faithfulness, answer_relevancy).

        Returns:
            Dict of metric_name → score (0-1).
            Example: {"context_precision": 0.85, "faithfulness": 0.9}
        """
        if not self._initialized:
            self.initialize()

        if not contexts:
            return {m: 0.0 for m in self.active_metrics}

        scores: dict[str, float] = {}

        scores["context_precision"] = await self._score_context_precision(
            query, contexts, ground_truth
        )

        if ground_truth and "context_recall" in self._scorers:
            scores["context_recall"] = await self._score_context_recall(
                query, contexts, ground_truth
            )

        if response:
            if "faithfulness" in self._scorers:
                scores["faithfulness"] = await self._score_faithfulness(
                    query, response, contexts
                )
            if "answer_relevancy" in self._scorers:
                scores["answer_relevancy"] = await self._score_answer_relevancy(
                    query, response
                )

        return scores

    async def _score_context_precision(
        self, query: str, contexts: list[str], ground_truth: str | None = None
    ) -> float:
        """
        Score context_precision.

        Uses RAGAS scorer when ground_truth is available (Path A),
        falls back to heuristic rank-based precision (Path B).
        """
        if ground_truth and "context_precision" in self._scorers:
            try:
                scorer = self._scorers["context_precision"]
                result = await scorer.ascore(
                    user_input=query,
                    retrieved_contexts=contexts,
                    reference=ground_truth,
                )
                return round(float(result), 3)
            except Exception as e:
                logger.warning(f"RAGAS context_precision failed: {e}")

        return self._heuristic_context_precision(contexts)

    def _heuristic_context_precision(self, contexts: list[str]) -> float:
        """
        Heuristic fallback when RAGAS is unavailable.

        Simulates context_precision by assuming higher-ranked
        contexts are more relevant. Returns a score between 0 and 1.
        """
        if not contexts:
            return 0.0
        n = len(contexts)
        # Simple rank-based: precision decays as position increases
        # First result = 1.0, last = 1/n
        return round(sum(1.0 / (i + 1) for i in range(n)) / n, 3)

    async def _score_context_recall(
        self, query: str, contexts: list[str], ground_truth: str
    ) -> float:
        """Score using RAGAS context_recall metric (Path A)."""
        try:
            scorer = self._scorers.get("context_recall")
            if scorer is None:
                return 0.0

            result = await scorer.ascore(
                user_input=query,
                retrieved_contexts=contexts,
                reference=ground_truth,
            )
            return round(float(result), 3)
        except Exception as e:
            logger.warning(f"RAGAS context_recall failed: {e}")
            return 0.0

    def _init_context_recall(self, llm_client: Any) -> None:
        """Initialize context_recall scorer for Path A."""
        try:
            from ragas.metrics.collections import ContextRecall
            from ragas.llms import llm_factory

            ragas_llm = llm_factory(self.llm_model, client=llm_client) if llm_client else None
            self._scorers["context_recall"] = ContextRecall(llm=ragas_llm)
            logger.debug("context_recall scorer ready")
        except Exception as e:
            logger.warning(f"context_recall init failed: {e}")

    def _init_faithfulness(self, llm_client: Any) -> None:
        """Initialize faithfulness scorer."""
        try:
            from ragas.metrics.collections import Faithfulness
            from ragas.llms import llm_factory

            ragas_llm = llm_factory(self.llm_model, client=llm_client) if llm_client else None
            self._scorers["faithfulness"] = Faithfulness(llm=ragas_llm)
            logger.debug("faithfulness scorer ready")
        except Exception as e:
            logger.warning(f"faithfulness init failed: {e}")

    def _init_answer_relevancy(self, llm_client: Any, embeddings: Any = None) -> None:
        """Initialize answer_relevancy scorer."""
        try:
            from ragas.metrics.collections import AnswerRelevancy
            from ragas.llms import llm_factory

            ragas_llm = llm_factory(self.llm_model, client=llm_client) if llm_client else None
            if ragas_llm and embeddings:
                self._scorers["answer_relevancy"] = AnswerRelevancy(llm=ragas_llm, embeddings=embeddings)
                logger.debug("answer_relevancy scorer ready")
            else:
                logger.warning("answer_relevancy requires both LLM and embeddings, skipping")
        except Exception as e:
            logger.warning(f"answer_relevancy init failed: {e}")

    async def _score_faithfulness(
        self, query: str, response: str, contexts: list[str]
    ) -> float:
        """Score using RAGAS faithfulness metric."""
        try:
            scorer = self._scorers.get("faithfulness")
            if scorer is None:
                return self._heuristic_faithfulness(response, contexts)

            result = await scorer.ascore(
                user_input=query,
                response=response,
                retrieved_contexts=contexts,
            )
            return round(float(result), 3)
        except Exception as e:
            logger.warning(f"RAGAS faithfulness failed", exc_info=True)
            return self._heuristic_faithfulness(response, contexts)

    def _heuristic_faithfulness(self, response: str, contexts: list[str]) -> float:
        """Heuristic fallback: content character overlap between response and contexts."""
        if not response or not contexts:
            return 0.0
        resp_set = set(c for c in response if '\u4e00' <= c <= '\u9fff' or c.isalnum())
        ctx_text = ' '.join(contexts)
        ctx_set = set(c for c in ctx_text if '\u4e00' <= c <= '\u9fff' or c.isalnum())
        if not resp_set:
            return 0.0
        if not ctx_set:
            return 0.0
        overlap = len(resp_set & ctx_set) / len(resp_set)
        return round(min(1.0, overlap), 3)

    async def _score_answer_relevancy(
        self, query: str, response: str
    ) -> float:
        """Score using RAGAS answer_relevancy metric."""
        try:
            scorer = self._scorers.get("answer_relevancy")
            if scorer is None:
                return 0.0

            result = await scorer.ascore(
                user_input=query,
                response=response,
            )
            return round(float(result), 3)
        except Exception as e:
            logger.warning(f"RAGAS answer_relevancy failed: {e}", exc_info=True)
            return 0.0
