/**
 * Session-related type definitions
 * 
 * Defines types for conversation sessions and their management.
 * 
 * @requirements 4.1
 */

import type { Message } from './chat';

/**
 * Language preference type.
 */
export type Language = 'zh' | 'en' | 'ja';

/**
 * A conversation session for tracking multi-turn interactions.
 */
export interface Session {
  id: string;
  createdAt: Date;
  lastActivity: Date;
  messageCount: number;
  languagePreference?: Language;
}

/**
 * A session with its associated messages.
 */
export interface SessionWithMessages extends Session {
  messages: Message[];
}

/**
 * Summary information for a session, used in session lists.
 */
export interface SessionSummary {
  id: string;
  createdAt: Date;
  lastActivity: Date;
  messageCount: number;
  preview?: string;
}

/**
 * Session creation input.
 */
export interface CreateSessionInput {
  languagePreference?: Language;
}

/**
 * Session storage format for local storage persistence.
 */
export interface SessionStorage {
  sessions: Session[];
  currentSessionId: string | null;
  language: Language;
}
