"""Response models for generation and formatting."""

from pydantic import BaseModel, Field


class Claim(BaseModel):
    """A factual claim in a generated response."""

    statement: str = Field(..., description="The factual claim")
    source_id: str = Field(..., description="ID of source document")
    source_excerpt: str = Field(..., description="Excerpt from source supporting the claim")


class GeneratedResponse(BaseModel):
    """Generated response with claim tracking."""

    content: str = Field(..., description="Generated response content")
    claims: list[Claim] = Field(default_factory=list, description="Factual claims with sources")
    source_ids: list[str] = Field(default_factory=list, description="All source document IDs")
    unavailable_info: list[str] = Field(
        default_factory=list, description="Requested information not available in sources"
    )

    def has_claims(self) -> bool:
        """Check if response contains any claims.

        Returns:
            True if response has at least one claim
        """
        return len(self.claims) > 0

    def has_unavailable_info(self) -> bool:
        """Check if any requested information was unavailable.

        Returns:
            True if any information was unavailable
        """
        return len(self.unavailable_info) > 0


class FaithfulnessResult(BaseModel):
    """Result of faithfulness check on a response."""

    is_faithful: bool = Field(..., description="Whether response is faithful to sources")
    ungrounded_claims: list[str] = Field(
        default_factory=list, description="Claims not grounded in sources"
    )
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in the result")


class Citation(BaseModel):
    """Citation to a source document."""

    id: str = Field(..., description="Citation identifier (e.g., '1', '2')")
    document_name: str = Field(..., description="Name of the source document")
    source_url: str | None = Field(None, description="URL to source if available")


class ResponseSection(BaseModel):
    """A section in a formatted response."""

    title: str = Field(..., description="Section title")
    content: str = Field(..., description="Section content")
    level: int = Field(default=1, ge=1, le=3, description="Heading level")


class FormattedResponse(BaseModel):
    """Final formatted response ready for display."""

    markdown: str = Field(..., description="Complete markdown-formatted response")
    sections: list[ResponseSection] = Field(default_factory=list, description="Response sections")
    citations: list[Citation] = Field(default_factory=list, description="Source citations")

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "markdown": "## Kinkaku-ji\n\nA Zen Buddhist temple...\n\n**Sources:**\n- [1] Kinkaku-ji Official Guide",
                "sections": [
                    {"title": "Kinkaku-ji", "content": "A Zen Buddhist temple...", "level": 2}
                ],
                "citations": [
                    {"id": "1", "document_name": "Kinkaku-ji Official Guide", "source_url": None}
                ],
            }
        }
