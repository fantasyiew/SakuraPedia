"""Unit tests for data models."""

import pytest
from datetime import datetime

from japan_tourist.models import (
    AccessInfo,
    AccessibilityInfo,
    AdmissionFee,
    AttractionDocument,
    Coordinates,
    Entity,
    EntityType,
    EvaluationCase,
    EvaluationReport,
    EvaluationResult,
    FaithfulnessResult,
    FormattedResponse,
    GeneratedResponse,
    Location,
    MultiLanguageText,
    OpeningHours,
    ParsedQuery,
    QueryIntent,
    RetrievalResult,
    SearchQuery,
    SeasonalInfo,
)


class TestMultiLanguageText:
    """Tests for MultiLanguageText model."""

    def test_get_requested_language(self) -> None:
        """Test getting text in requested language."""
        text = MultiLanguageText(en="Hello", zh="你好", ja="こんにちは")
        assert text.get("en") == "Hello"
        assert text.get("zh") == "你好"
        assert text.get("ja") == "こんにちは"

    def test_fallback_to_english(self) -> None:
        """Test fallback to English when requested language not available."""
        text = MultiLanguageText(en="Hello", zh=None, ja=None)
        assert text.get("zh") == "Hello"

    def test_fallback_chain(self) -> None:
        """Test fallback chain when multiple languages missing."""
        text = MultiLanguageText(en=None, zh="你好", ja=None)
        assert text.get("ja") == "你好"

    def test_all_none_returns_none(self) -> None:
        """Test that None is returned when all languages are None."""
        text = MultiLanguageText(en=None, zh=None, ja=None)
        assert text.get("en") is None


class TestAttractionDocument:
    """Tests for AttractionDocument model."""

    def test_create_minimal_attraction(self) -> None:
        """Test creating attraction with minimal required fields."""
        attraction = AttractionDocument(
            id="test-001",
            name=MultiLanguageText(en="Test Attraction"),
            location=Location(prefecture="Tokyo", city="Tokyo"),
            description=MultiLanguageText(en="A test attraction"),
            source="test",
            last_updated=datetime.utcnow(),
        )
        assert attraction.id == "test-001"
        assert attraction.opening_hours is None
        assert attraction.admission_fee is None
        assert attraction.access is None

    def test_has_practical_info(self) -> None:
        """Test checking for practical information."""
        attraction_with_info = AttractionDocument(
            id="test-001",
            name=MultiLanguageText(en="Test"),
            location=Location(prefecture="Tokyo", city="Tokyo"),
            description=MultiLanguageText(en="Test"),
            source="test",
            last_updated=datetime.utcnow(),
            opening_hours=OpeningHours(open="09:00", close="17:00"),
        )
        assert attraction_with_info.has_practical_info() is True

        attraction_without_info = AttractionDocument(
            id="test-002",
            name=MultiLanguageText(en="Test"),
            location=Location(prefecture="Tokyo", city="Tokyo"),
            description=MultiLanguageText(en="Test"),
            source="test",
            last_updated=datetime.utcnow(),
        )
        assert attraction_without_info.has_practical_info() is False

    def test_get_missing_info_fields(self) -> None:
        """Test getting list of missing information fields."""
        attraction = AttractionDocument(
            id="test-001",
            name=MultiLanguageText(en="Test"),
            location=Location(prefecture="Tokyo", city="Tokyo"),
            description=MultiLanguageText(en="Test"),
            source="test",
            last_updated=datetime.utcnow(),
        )
        missing = attraction.get_missing_info_fields()
        assert "opening_hours" in missing
        assert "admission_fee" in missing
        assert "access" in missing


class TestParsedQuery:
    """Tests for ParsedQuery model."""

    def test_get_entities_by_type(self) -> None:
        """Test filtering entities by type."""
        query = ParsedQuery(
            raw_query="Tell me about temples in Kyoto",
            language="en",
            intent=QueryIntent.REGIONAL_EXPLORATION,
            entities=[
                Entity(type=EntityType.LOCATION, value="Kyoto", normalized_value="Kyoto"),
                Entity(type=EntityType.ATTRACTION_TYPE, value="temples", normalized_value="temple"),
            ],
            confidence=0.9,
        )
        locations = query.get_entities_by_type(EntityType.LOCATION)
        assert len(locations) == 1
        assert locations[0].normalized_value == "Kyoto"

    def test_get_locations(self) -> None:
        """Test getting all location entities."""
        query = ParsedQuery(
            raw_query="Compare temples in Kyoto and Nara",
            language="en",
            intent=QueryIntent.COMPARISON,
            entities=[
                Entity(type=EntityType.LOCATION, value="Kyoto", normalized_value="Kyoto"),
                Entity(type=EntityType.LOCATION, value="Nara", normalized_value="Nara"),
            ],
            confidence=0.85,
        )
        locations = query.get_locations()
        assert "Kyoto" in locations
        assert "Nara" in locations


class TestSearchQuery:
    """Tests for SearchQuery model."""

    def test_validate_weights_valid(self) -> None:
        """Test weight validation with valid weights."""
        query = SearchQuery(
            vector_query="test query",
            hybrid_weights=(0.7, 0.3),
        )
        assert query.validate_weights() is True

    def test_validate_weights_invalid(self) -> None:
        """Test weight validation with invalid weights."""
        query = SearchQuery(
            vector_query="test query",
            hybrid_weights=(0.5, 0.6),
        )
        assert query.validate_weights() is False


class TestGeneratedResponse:
    """Tests for GeneratedResponse model."""

    def test_has_unavailable_info(self) -> None:
        """Test checking for unavailable information."""
        response = GeneratedResponse(
            content="This is a response",
            unavailable_info=["opening_hours", "admission_fee"],
        )
        assert response.has_unavailable_info() is True

    def test_has_claims(self) -> None:
        """Test checking for claims."""
        response_with_claims = GeneratedResponse(
            content="Test",
            claims=[{"statement": "Test claim", "source_id": "1", "source_excerpt": "Test"}],
        )
        assert response_with_claims.has_claims() is True

        response_without_claims = GeneratedResponse(content="Test")
        assert response_without_claims.has_claims() is False


class TestRetrievalResult:
    """Tests for RetrievalResult model."""

    def test_is_empty(self) -> None:
        """Test checking if result is empty."""
        empty_result = RetrievalResult(documents=[], scores=[], query_time_ms=10.0, total_count=0)
        assert empty_result.is_empty() is True

        non_empty_result = RetrievalResult(
            documents=[
                AttractionDocument(
                    id="test",
                    name=MultiLanguageText(en="Test"),
                    location=Location(prefecture="Tokyo", city="Tokyo"),
                    description=MultiLanguageText(en="Test"),
                    source="test",
                    last_updated=datetime.utcnow(),
                )
            ],
            scores=[0.9],
            query_time_ms=10.0,
            total_count=1,
        )
        assert non_empty_result.is_empty() is False


class TestEvaluationReport:
    """Tests for EvaluationReport model."""

    def test_pass_rate(self) -> None:
        """Test pass rate calculation."""
        report = EvaluationReport(
            id="report-001",
            total_cases=10,
            passed_cases=8,
            failed_cases=2,
        )
        assert report.pass_rate == 80.0

    def test_pass_rate_zero_cases(self) -> None:
        """Test pass rate with zero cases."""
        report = EvaluationReport(
            id="report-002",
            total_cases=0,
            passed_cases=0,
            failed_cases=0,
        )
        assert report.pass_rate == 0.0
