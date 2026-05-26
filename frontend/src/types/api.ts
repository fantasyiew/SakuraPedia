/**
 * API request and response type definitions
 * 
 * Defines types for all API endpoints used by the frontend.
 * 
 * @requirements 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7
 */

import type { AttractionDocument } from './attraction';
import type { Citation, AttractionReference, Message } from './chat';
import type { Language, Session } from './session';

// ============ Query API Types ============

/**
 * Request for natural language query.
 */
export interface QueryRequest {
  query: string;
  session_id: string;
  language?: Language;
}

/**
 * Response from natural language query.
 */
export interface QueryResponse {
  response: string;
  citations: Citation[];
  attractions: AttractionReference[];
  session_id: string;
}

// ============ Search API Types ============

/**
 * Search filters for attraction search.
 */
export interface SearchFilters {
  location?: string[];
  type?: string[];
}

/**
 * Request for attraction search.
 */
export interface SearchRequest {
  query: string;
  filters?: SearchFilters;
  limit?: number;
}

/**
 * Response from attraction search.
 */
export interface SearchResponse {
  results: AttractionDocument[];
  total: number;
}

// ============ Session API Types ============

/**
 * Request to create a new session.
 */
export interface CreateSessionRequest {
  language_preference?: Language;
}

/**
 * Response from session creation.
 */
export interface CreateSessionResponse {
  session: Session;
}

/**
 * Request to get session messages.
 */
export interface GetSessionMessagesRequest {
  session_id: string;
  limit?: number;
  offset?: number;
}

/**
 * Response from session messages retrieval.
 */
export interface GetSessionMessagesResponse {
  session: Session;
  messages: Message[];
}

/**
 * Request to list sessions.
 */
export interface ListSessionsRequest {
  limit?: number;
  offset?: number;
}

/**
 * Response from session listing.
 */
export interface ListSessionsResponse {
  sessions: Session[];
  total: number;
}

/**
 * Request to delete a session.
 */
export interface DeleteSessionRequest {
  session_id: string;
}

// ============ Attraction API Types ============

/**
 * Request to get attraction details.
 */
export interface GetAttractionRequest {
  attraction_id: string;
}

/**
 * Response from attraction detail retrieval.
 */
export interface GetAttractionResponse {
  attraction: AttractionDocument;
}

// ============ Error Types ============

/**
 * API error response structure.
 */
export interface ApiError {
  code: string;
  message: string;
  status: number;
  details?: unknown;
}

/**
 * User-facing error with actionable information.
 */
export interface UserFacingError {
  message: string;
  retryable: boolean;
  action?: {
    label: string;
    onClick: () => void;
  };
}

// ============ API Client Configuration ============

/**
 * API client configuration options.
 */
export interface ApiClientConfig {
  baseUrl: string;
  timeout?: number;
  headers?: Record<string, string>;
}

// ============ UI State Types ============

/**
 * Global application UI state.
 * 
 * @requirements 8.1, 8.2, 8.3
 */
export interface AppState {
  currentSessionId: string | null;
  language: 'zh' | 'en' | 'ja';
  sidebarOpen: boolean;
  theme: 'light' | 'dark';
}

/**
 * Chat-specific UI state.
 * 
 * @requirements 8.1, 8.2, 8.3
 */
export interface ChatState {
  messages: Message[];
  isLoading: boolean;
  error: string | null;
}
