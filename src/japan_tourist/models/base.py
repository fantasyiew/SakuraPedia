"""Base models and types for the Japan Tourist Attractions system."""

from typing import Literal

from pydantic import BaseModel, Field


class MultiLanguageText(BaseModel):
    """Text in multiple languages with fallback support."""

    en: str | None = None
    zh: str | None = None
    ja: str | None = None

    def get(self, language: str) -> str | None:
        """Get text in specified language with fallback.

        Args:
            language: Language code (zh, en, ja)

        Returns:
            Text in specified language, or fallback to available language
        """
        # Try requested language first
        text = getattr(self, language, None)
        if text:
            return text

        # Fallback order: en -> zh -> ja
        for fallback_lang in ["en", "zh", "ja"]:
            fallback_text = getattr(self, fallback_lang, None)
            if fallback_text:
                return fallback_text

        return None

    def get_required(self, language: str) -> str:
        """Get text in specified language, raising error if not available.

        Args:
            language: Language code (zh, en, ja)

        Returns:
            Text in specified language

        Raises:
            ValueError: If no text is available in any language
        """
        text = self.get(language)
        if text is None:
            raise ValueError("No text available in any language")
        return text


class Coordinates(BaseModel):
    """Geographic coordinates."""

    lat: float = Field(..., description="Latitude")
    lng: float = Field(..., description="Longitude")


class Location(BaseModel):
    """Geographic location information."""

    prefecture: str = Field(..., description="Prefecture name")
    city: str = Field(..., description="City name")
    address: str | None = Field(None, description="Detailed address")
    coordinates: Coordinates | None = Field(None, description="GPS coordinates")


class SeasonalHours(BaseModel):
    """Seasonal opening hours variation."""

    season: Literal["spring", "summer", "autumn", "winter"]
    open: str
    close: str
    notes: MultiLanguageText | None = None


class OpeningHours(BaseModel):
    """Opening hours information."""

    open: str = Field(..., description="Opening time (HH:MM format)")
    close: str = Field(..., description="Closing time (HH:MM format)")
    notes: MultiLanguageText | None = None
    seasonal_variations: list[SeasonalHours] | None = None


class AdmissionFee(BaseModel):
    """Admission fee information."""

    adult: float | None = Field(None, description="Adult admission fee")
    child: float | None = Field(None, description="Child admission fee")
    senior: float | None = Field(None, description="Senior admission fee")
    currency: str = Field(default="JPY", description="Currency code")
    notes: MultiLanguageText | None = None


class AccessInfo(BaseModel):
    """Access and transportation information."""

    nearest_station: str | None = Field(None, description="Nearest train/subway station")
    walking_time: int | None = Field(None, description="Walking time from station in minutes")
    bus_route: str | None = Field(None, description="Bus route information")
    parking: MultiLanguageText | None = None


class SeasonalInfo(BaseModel):
    """Seasonal information and highlights."""

    season: Literal["spring", "summer", "autumn", "winter"]
    highlights: MultiLanguageText = Field(..., description="Seasonal highlights")
    best_time: str | None = Field(None, description="Best time to visit")


class AccessibilityInfo(BaseModel):
    """Accessibility information."""

    wheelchair_accessible: bool | None = Field(None, description="Wheelchair accessibility")
    facilities: list[str] = Field(default_factory=list, description="Accessibility facilities")
    notes: MultiLanguageText | None = None
