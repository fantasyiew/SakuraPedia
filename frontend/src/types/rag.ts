/**
 * RAG evaluation and retrieval strategy types
 */

/**
 * Retrieval strategy types
 */
export type RetrievalStrategy = 
  | 'vector_only'
  | 'keyword_only'
  | 'hybrid'
  | 'semantic_chunk'
  | 'metadata_filtered';

/**
 * Retrieval strategy configuration
 */
export interface StrategyConfig {
  id: RetrievalStrategy;
  name: string;
  description: string;
  params?: Record<string, unknown>;
}

/**
 * Search result item
 */
export interface SearchResult {
  id: string;
  content: string;
  score: number;
  metadata: {
    name: string;
    spot_id: string;
    content_type: 'summary' | 'detail' | 'detail_chunk';
    keywords: string[];
    seasons: string;
    chunk_index?: number;
  };
}

/**
 * RAG evaluation metrics
 */
export interface RAGEvaluation {
  retrievalTime: number;
  totalResults: number;
  relevanceScore: number;
  diversityScore: number;
  precision: number;
  recall: number;
  f1Score: number;
  faithfulness: number | undefined;
  answerRelevancy: number | undefined;
}

/**
 * Document upload status
 */
export type UploadStatus = 'idle' | 'uploading' | 'processing' | 'success' | 'error';

/**
 * Document upload result
 */
export interface UploadResult {
  filename: string;
  documentId: string;
  chunksCount: number;
  status: UploadStatus;
  error?: string;
}

/**
 * Knowledge base document
 */
export interface KnowledgeDocument {
  id: string;
  filename: string;
  uploadedAt: Date;
  chunksCount: number;
  status: 'ready' | 'processing' | 'error';
}

/**
 * Ranked search result with original and reranked position info
 */
export interface RankedSearchResult {
  result: SearchResult;
  original_rank: number;
  reranked_rank: number;
  original_score: number;
  reranked_score: number;
}

/**
 * Complete reranking result
 */
export interface RerankResult {
  query: string;
  original_results: RankedSearchResult[];
  reranked_results: RankedSearchResult[];
  top_k: number;
  original_count: number;
  rerank_model: string;
  rerank_time_ms: number;
}

/**
 * Chat message with streaming support
 */
export interface StreamingMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  isStreaming: boolean;
  isGenerating: boolean;
  timestamp: Date;
  sources?: SearchResult[];
  evaluation?: RAGEvaluation;
  rerankResult?: RerankResult;
  appliedFilters?: Record<string, string[]>;
}
