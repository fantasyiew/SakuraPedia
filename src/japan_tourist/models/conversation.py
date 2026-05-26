"""Conversation and session models for multi-turn interactions."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ConversationSession(BaseModel):
    """Conversation session for tracking multi-turn interactions."""

    id: str = Field(..., description="Unique session identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Session creation time")
    last_activity: datetime = Field(
        default_factory=datetime.utcnow, description="Last activity timestamp"
    )
    message_count: int = Field(default=0, description="Number of messages in session")
    language_preference: str | None = Field(None, description="User's preferred language")


class ConversationMessage(BaseModel):
    """A single message in a conversation."""

    id: str = Field(..., description="Unique message identifier")
    session_id: str = Field(..., description="Session this message belongs to")
    role: Literal["user", "assistant"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    sources: list[str] | None = Field(None, description="Source document IDs for assistant messages")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")


class ConversationContext(BaseModel):
    """Context for multi-turn conversations.

    This model maintains the state needed for contextual query parsing
    and response generation across multiple turns.
    """

    session_id: str = Field(..., description="Session identifier")
    recent_messages: list[ConversationMessage] = Field(
        default_factory=list, description="Recent conversation history"
    )
    mentioned_attractions: list[str] = Field(
        default_factory=list, description="Attraction IDs mentioned in conversation"
    )
    mentioned_locations: list[str] = Field(
        default_factory=list, description="Location names mentioned in conversation"
    )
    user_language: str = Field(default="en", description="Detected user language")

    def add_message(self, message: ConversationMessage) -> None:
        """Add a message to the conversation history.

        Args:
            message: Message to add
        """
        self.recent_messages.append(message)
        # Keep only last 10 messages for context
        if len(self.recent_messages) > 10:
            self.recent_messages = self.recent_messages[-10:]

    def get_last_user_message(self) -> ConversationMessage | None:
        """Get the most recent user message.

        Returns:
            Last user message or None if no user messages
        """
        for message in reversed(self.recent_messages):
            if message.role == "user":
                return message
        return None

    def get_last_assistant_message(self) -> ConversationMessage | None:
        """Get the most recent assistant message.

        Returns:
            Last assistant message or None if no assistant messages
        """
        for message in reversed(self.recent_messages):
            if message.role == "assistant":
                return message
        return None
