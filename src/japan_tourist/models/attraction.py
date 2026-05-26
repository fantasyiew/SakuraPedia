"""Attraction document model."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .base import (
    AccessInfo,
    AccessibilityInfo,
    AdmissionFee,
    Location,
    MultiLanguageText,
    OpeningHours,
    SeasonalInfo,
)


class AttractionDocument(BaseModel):
    """Core document model for tourist attractions.

    This model represents a tourist attraction with multi-language support
    and optional practical information. All optional fields may be None
    if the information is not available in the knowledge base.
    """

    id: str = Field(..., description="Unique document identifier")
    name: MultiLanguageText = Field(..., description="Attraction name in all supported languages")
    location: Location = Field(..., description="Geographic location")
    description: MultiLanguageText = Field(..., description="Detailed description")
    attraction_type: list[str] = Field(
        default_factory=list, description="Types: temple, shrine, museum, park, etc."
    )

    # Optional practical information - may be None if not available
    opening_hours: OpeningHours | None = Field(
        None, description="Opening hours (may not be available)"
    )
    admission_fee: AdmissionFee | None = Field(
        None, description="Admission fees (may not be available)"
    )
    access: AccessInfo | None = Field(None, description="Access information (may not be available)")

    # Rich content
    highlights: list[MultiLanguageText] = Field(
        default_factory=list, description="Key highlights"
    )
    seasonal_info: list[SeasonalInfo] = Field(
        default_factory=list, description="Seasonal information"
    )
    tips: list[MultiLanguageText] = Field(default_factory=list, description="Practical tips")
    cultural_context: MultiLanguageText | None = Field(None, description="Cultural background")

    # Accessibility
    accessibility: AccessibilityInfo | None = Field(
        None, description="Accessibility information (may not be available)"
    )

    # Metadata
    source: str = Field(..., description="Data source identifier")
    last_updated: datetime = Field(..., description="Last update timestamp")
    language: str = Field(default="en", description="Primary language of the document")

    # Embedding vector (excluded from JSON serialization)
    embedding: list[float] | None = Field(None, exclude=True, description="Embedding vector")

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "id": "kinkaku-ji-kyoto",
                "name": {"en": "Kinkaku-ji", "zh": "金阁寺", "ja": "金閣寺"},
                "location": {
                    "prefecture": "Kyoto",
                    "city": "Kyoto",
                    "address": "1 Kinkakujicho, Kita Ward",
                    "coordinates": {"lat": 35.0394, "lng": 135.7292},
                },
                "description": {
                    "en": "A Zen Buddhist temple officially known as Rokuon-ji...",
                    "zh": "正式名称为鹿苑寺的禅宗佛教寺庙...",
                    "ja": "正式名称は鹿苑寺という禅宗仏教寺院...",
                },
                "attraction_type": ["temple", "unesco_heritage"],
                "opening_hours": {"open": "09:00", "close": "17:00", "notes": {"en": "Open year-round"}},
                "admission_fee": {"adult": 500, "currency": "JPY"},
                "source": "japan-guide.com",
                "last_updated": "2024-01-15T10:30:00Z",
                "language": "en",
            }
        }

    def get_name(self, language: str) -> str | None:
        """Get attraction name in specified language.

        Args:
            language: Language code (zh, en, ja)

        Returns:
            Name in specified language or fallback
        """
        return self.name.get(language)

    def get_description(self, language: str) -> str | None:
        """Get description in specified language.

        Args:
            language: Language code (zh, en, ja)

        Returns:
            Description in specified language or fallback
        """
        return self.description.get(language)

    def has_practical_info(self) -> bool:
        """Check if any practical information is available.

        Returns:
            True if opening hours, admission fee, or access info is available
        """
        return any([self.opening_hours, self.admission_fee, self.access])

    def get_missing_info_fields(self) -> list[str]:
        """Get list of missing practical information fields.

        Returns:
            List of field names that are not available
        """
        missing = []
        if not self.opening_hours:
            missing.append("opening_hours")
        if not self.admission_fee:
            missing.append("admission_fee")
        if not self.access:
            missing.append("access")
        return missing
