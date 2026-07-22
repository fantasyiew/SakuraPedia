"""Query-related models for parsing and search."""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class QueryIntent(str, Enum):
    """Intent classification for user queries."""

    SPECIFIC_ATTRACTION = "specific_attraction"
    REGIONAL_EXPLORATION = "regional_exploration"
    COMPARISON = "comparison"
    RECOMMENDATION = "recommendation"
    PRACTICAL_INFO = "practical_info"
    UNKNOWN = "unknown"


class EntityType(str, Enum):
    """Types of entities that can be extracted from queries."""

    LOCATION = "location"
    ATTRACTION = "attraction"
    ATTRACTION_TYPE = "attraction_type"
    TEMPORAL = "temporal"


class Entity(BaseModel):
    """Extracted entity from a query."""

    type: EntityType = Field(..., description="Type of entity")
    value: str = Field(..., description="Original value from query")
    normalized_value: str = Field(..., description="Normalized/standardized value")


class ParsedQuery(BaseModel):
    """Structured representation of a parsed user query."""

    raw_query: str = Field(..., description="Original user query")
    language: Literal["zh", "en", "ja"] = Field(..., description="Detected query language")
    intent: QueryIntent = Field(..., description="Classified query intent")
    entities: list[Entity] = Field(default_factory=list, description="Extracted entities")
    constraints: dict[str, Any] = Field(default_factory=dict, description="Query constraints")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")

    def get_entities_by_type(self, entity_type: EntityType) -> list[Entity]:
        """Get all entities of a specific type.

        Args:
            entity_type: Type of entities to retrieve

        Returns:
            List of entities matching the type
        """
        return [e for e in self.entities if e.type == entity_type]

    def get_locations(self) -> list[str]:
        """Get all location entity values.

        Returns:
            List of normalized location names
        """
        return [e.normalized_value for e in self.get_entities_by_type(EntityType.LOCATION)]

    def get_attraction_types(self) -> list[str]:
        """Get all attraction type entity values.

        Returns:
            List of normalized attraction types
        """
        return [e.normalized_value for e in self.get_entities_by_type(EntityType.ATTRACTION_TYPE)]


class SearchQuery(BaseModel):
    """Optimized search query for vector database."""

    vector_query: str = Field(..., description="Query text for vector search")
    keyword_filters: dict[str, list[str]] = Field(
        default_factory=dict, description="Keyword filters for metadata"
    )
    hybrid_weights: tuple[float, float] = Field(
        default=(0.7, 0.3),
        description="Weights for (semantic, keyword) search. "
        "Only used when fusion_method is 'linear_weighted'.",
    )
    top_k: int = Field(default=10, ge=1, le=20, description="Number of results to retrieve")
    similarity_threshold: float = Field(
        default=0.7, ge=0.0, le=1.0, description="Minimum similarity score"
    )

    def validate_weights(self) -> bool:
        """Validate that hybrid weights sum to approximately 1.0.

        Returns:
            True if weights are valid
        """
        semantic, keyword = self.hybrid_weights
        return abs(semantic + keyword - 1.0) < 0.001
