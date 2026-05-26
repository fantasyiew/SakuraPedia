"""Data models for the Japan Tourist Attractions system."""

from .attraction import AttractionDocument
from .base import (
    AccessInfo,
    AccessibilityInfo,
    AdmissionFee,
    Coordinates,
    Location,
    MultiLanguageText,
    OpeningHours,
    SeasonalHours,
    SeasonalInfo,
)
from .conversation import ConversationContext, ConversationMessage, ConversationSession
from .document import (
    AttractionInput,
    ContentType,
    DocumentMetadata,
    RankedSearchResult,
    RerankResult,
    SearchResult,
    SearchResponse,
    UploadResponse,
    UploadResult,
    VectorDocument as DocVectorDocument,
)
from .query import Entity, EntityType, ParsedQuery, QueryIntent, SearchQuery
from .response import (
    Citation,
    Claim,
    FaithfulnessResult,
    FormattedResponse,
    GeneratedResponse,
    ResponseSection,
)
from .retrieval import (
    EvaluationCase,
    EvaluationReport,
    EvaluationResult,
    RelevanceGrade,
    RetrievalResult,
    VectorDocument,
)

__all__ = [
    # Base models
    "MultiLanguageText",
    "Coordinates",
    "Location",
    "SeasonalHours",
    "OpeningHours",
    "AdmissionFee",
    "AccessInfo",
    "SeasonalInfo",
    "AccessibilityInfo",
    # Attraction model
    "AttractionDocument",
    # Conversation models
    "ConversationSession",
    "ConversationMessage",
    "ConversationContext",
    # Query models
    "Entity",
    "EntityType",
    "QueryIntent",
    "ParsedQuery",
    "SearchQuery",
    # Response models
    "Claim",
    "GeneratedResponse",
    "FaithfulnessResult",
    "Citation",
    "ResponseSection",
    "FormattedResponse",
    # Retrieval models
    "RetrievalResult",
    "RelevanceGrade",
    "VectorDocument",
    # Document models
    "AttractionInput",
    "ContentType",
    "DocumentMetadata",
    "DocVectorDocument",
    "UploadResult",
    "UploadResponse",
    "SearchResult",
    "SearchResponse",
    "RankedSearchResult",
    "RerankResult",
]
