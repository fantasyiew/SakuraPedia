/**
 * TypeScript type definitions for the Japan Tourist Attractions Encyclopedia
 * 
 * This module exports all TypeScript interfaces and types used throughout the application.
 * 
 * @module types
 */

// Base attraction types
export type {
  MultiLanguageText,
  Coordinates,
  Location,
  SeasonalHours,
  OpeningHours,
  AdmissionFee,
  AccessInfo,
  SeasonalInfo,
  AccessibilityInfo,
  AttractionDocument,
} from './attraction';

// Chat types
export type {
  Citation,
  AttractionReference,
  Message,
  MessageInput,
} from './chat';

// Session types
export type {
  Language,
  Session,
  SessionWithMessages,
  SessionSummary,
  CreateSessionInput,
  SessionStorage,
} from './session';

// API types
export type {
  QueryRequest,
  QueryResponse,
  SearchFilters,
  SearchRequest,
  SearchResponse,
  CreateSessionRequest,
  CreateSessionResponse,
  GetSessionMessagesRequest,
  GetSessionMessagesResponse,
  ListSessionsRequest,
  ListSessionsResponse,
  DeleteSessionRequest,
  GetAttractionRequest,
  GetAttractionResponse,
  ApiError,
  UserFacingError,
  ApiClientConfig,
  AppState,
  ChatState,
} from './api';

// RAG types
export type {
  RetrievalStrategy,
  StrategyConfig,
  SearchResult,
  RAGEvaluation,
  UploadStatus,
  UploadResult,
  KnowledgeDocument,
  StreamingMessage,
  RankedSearchResult,
  RerankResult,
} from './rag';
