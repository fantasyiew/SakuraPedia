"""Retrieval and evaluation models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .attraction import AttractionDocument


class RetrievalResult(BaseModel):
    """Result of a retrieval operation."""

    documents: list[AttractionDocument] = Field(
        default_factory=list, description="Retrieved documents"
    )
    scores: list[float] = Field(default_factory=list, description="Similarity scores")
    query_time_ms: float = Field(..., description="Query execution time in milliseconds")
    total_count: int = Field(..., description="Total matching documents before top-k")

    def is_empty(self) -> bool:
        """Check if no documents were retrieved.

        Returns:
            True if no documents were retrieved
        """
        return len(self.documents) == 0

    def get_top_document(self) -> AttractionDocument | None:
        """Get the highest-scoring document.

        Returns:
            Top document or None if no documents
        """
        return self.documents[0] if self.documents else None


class RelevanceGrade(BaseModel):
    """Result of relevance grading."""

    is_relevant: bool = Field(..., description="Whether documents are relevant to query")
    relevance_scores: list[float] = Field(
        default_factory=list, description="Per-document relevance scores"
    )
    reasoning: str = Field(..., description="Explanation of the grading decision")
    suggested_refinements: list[str] = Field(
        default_factory=list, description="Suggested query refinements"
    )


class VectorDocument(BaseModel):
    """Schema for Qdrant vector storage."""

    id: str = Field(..., description="Document ID (same as AttractionDocument.id)")
    vector: list[float] = Field(..., description="Embedding vector")
    payload: dict[str, Any] = Field(..., description="Flattened document data for filtering")


class EvaluationCase(BaseModel):
    """A single test case for RAG evaluation."""

    id: str = Field(..., description="Test case identifier")
    query: str = Field(..., description="User query")
    expected_answer: str | None = Field(None, description="Ground truth answer")
    expected_sources: list[str] | None = Field(None, description="Expected source document IDs")
    language: str = Field(default="en", description="Query language")
    query_type: str = Field(..., description="Type of query (specific, regional, etc.)")


class EvaluationResult(BaseModel):
    """Result of evaluating a single query."""

    case_id: str = Field(..., description="Test case identifier")
    query: str = Field(..., description="Original query")
    generated_answer: str = Field(..., description="Generated response")
    sources: list[str] = Field(default_factory=list, description="Retrieved source IDs")
    metrics: dict[str, float] = Field(default_factory=dict, description="Metric scores")
    passed: bool = Field(..., description="Whether evaluation passed thresholds")


class EvaluationReport(BaseModel):
    """Comprehensive evaluation report."""

    id: str = Field(..., description="Report identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Report timestamp")
    total_cases: int = Field(..., description="Total test cases evaluated")
    passed_cases: int = Field(..., description="Number of passed cases")
    failed_cases: int = Field(..., description="Number of failed cases")
    average_metrics: dict[str, float] = Field(
        default_factory=dict, description="Average scores per metric"
    )
    results: list[EvaluationResult] = Field(default_factory=list, description="Individual results")

    @property
    def pass_rate(self) -> float:
        """Calculate pass rate.

        Returns:
            Pass rate as a percentage
        """
        if self.total_cases == 0:
            return 0.0
        return (self.passed_cases / self.total_cases) * 100
