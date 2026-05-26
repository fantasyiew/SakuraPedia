/**
 * Chat-related type definitions
 * 
 * Defines types for messages, citations, and attraction references in chat.
 * 
 * @requirements 1.1, 3.1
 */

import type { MultiLanguageText, Location } from './attraction';

/**
 * Citation to a source document referenced in an AI response.
 */
export interface Citation {
  id: string;
  documentName: string;
  sourceUrl?: string;
}

/**
 * Reference to an attraction mentioned in an AI response.
 * Contains minimal information for display in the chat.
 */
export interface AttractionReference {
  id: string;
  name: MultiLanguageText;
  location: Location;
}

/**
 * A single message in a conversation.
 */
export interface Message {
  id: string;
  sessionId: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  citations?: Citation[];
  attractions?: AttractionReference[];
  metadata?: Record<string, unknown>;
}

/**
 * Message input for creating a new message.
 */
export interface MessageInput {
  content: string;
  sessionId: string;
}
