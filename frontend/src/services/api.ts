/**
 * API service for communicating with the backend.
 */

import type { RetrievalStrategy, SearchResult, RAGEvaluation, RerankResult } from '../types';

const API_BASE_URL = 'http://localhost:8000';

/**
 * Chat API service
 */
export const chatApi = {
  /**
   * Send a query and get AI response
   */
  async query(params: {
    query: string;
    strategy?: RetrievalStrategy;
    topK?: number;
    useRerank?: boolean;
  }): Promise<{
    id: string;
    role: string;
    content: string;
    sources: SearchResult[];
    evaluation: RAGEvaluation;
    rerank_result?: RerankResult;
  }> {
    const response = await fetch(`${API_BASE_URL}/api/chat/query`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        query: params.query,
        strategy: params.strategy || 'hybrid',
        top_k: params.topK || 5,
        use_rerank: params.useRerank ?? true,
      }),
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    return response.json();
  },

  /**
   * Stream a query response
   */
  async *streamQuery(params: {
    query: string;
    strategy?: RetrievalStrategy;
    topK?: number;
    useRerank?: boolean;
  }): AsyncGenerator<{
    type: 'sources' | 'token' | 'rerank' | 'filters' | 'done' | 'error';
    sources?: SearchResult[];
    content?: string;
    index?: number;
    total_tokens?: number;
    message?: string;
    evaluation?: {
      retrievalTime: number;
      totalResults: number;
      relevanceScore: number;
      diversityScore: number;
      precision: number;
      recall: number;
      f1Score: number;
      faithfulness: number | undefined;
      answerRelevancy: number | undefined;
    };
    rerank?: RerankResult;
    applied_filters?: Record<string, string[]>;
  }> {
    const response = await fetch(`${API_BASE_URL}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        query: params.query,
        strategy: params.strategy || 'hybrid',
        top_k: params.topK || 5,
        use_rerank: params.useRerank ?? true,
      }),
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error('No response body');
    }

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            yield data;
          } catch {
            // Skip invalid JSON
          }
        }
      }
    }
  },
};

/**
 * Document API service
 */
export const documentApi = {
  /**
   * Upload documents
   */
  async upload(files: File[]): Promise<{
    results: Array<{
      filename: string;
      document_id: string;
      chunks_count: number;
      status: string;
      error?: string;
    }>;
    total_chunks: number;
    processing_time_ms: number;
  }> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });

    // Create AbortController for timeout (5 minutes for large files)
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5 * 60 * 1000);

    try {
      const response = await fetch(`${API_BASE_URL}/api/documents/upload`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`API error: ${response.status} - ${errorText}`);
      }

      return response.json();
    } catch (error) {
      clearTimeout(timeoutId);
      if (error instanceof Error && error.name === 'AbortError') {
        throw new Error('上传超时，请检查文件大小或后端服务状态');
      }
      throw error;
    }
  },

  /**
   * Search documents
   */
  async search(params: {
    query: string;
    strategy?: RetrievalStrategy;
    topK?: number;
    filters?: Record<string, unknown>;
  }): Promise<{
    results: SearchResult[];
    total: number;
    query: string;
    strategy: string;
    retrieval_time_ms: number;
  }> {
    const queryParams = new URLSearchParams({
      query: params.query,
      strategy: params.strategy || 'hybrid',
      top_k: String(params.topK || 5),
    });

    if (params.filters) {
      queryParams.append('filters', JSON.stringify(params.filters));
    }

    const response = await fetch(
      `${API_BASE_URL}/api/documents/search?${queryParams}`
    );

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    return response.json();
  },

  /**
   * Get document count
   */
  async getCount(): Promise<{ count: number }> {
    const response = await fetch(`${API_BASE_URL}/api/documents/count`);
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    return response.json();
  },
};

/**
 * Evaluation API service
 */
/** Reranking comparison data from evaluation endpoints */
export interface RerankComparison {
  enabled: boolean;
  rerank_time_ms: number;
  rerank_model: string;
  original_metrics: Record<string, number>;
  original_results: SearchResult[];
  original_response: string;
  reranked_metrics: Record<string, number>;
  reranked_results: SearchResult[];
  reranked_response: string;
}

export const evaluationApi = {
  /**
   * Evaluate a single strategy (non-streaming).
   */
  async metrics(params: {
    query: string;
    strategy: RetrievalStrategy;
    topK?: number;
    ground_truth?: string;
    useRerank?: boolean;
  }): Promise<{
    query: string;
    strategy: string;
    retrieval_time_ms: number;
    total_results: number;
    metrics: Record<string, number>;
    results: SearchResult[];
    rerank: RerankComparison | null;
  }> {
    const searchParams = new URLSearchParams({
      query: params.query,
      strategy: params.strategy,
      top_k: String(params.topK || 5),
    });
    if (params.ground_truth) {
      searchParams.set('ground_truth', params.ground_truth);
    }
    if (params.useRerank) {
      searchParams.set('use_rerank', 'true');
    }

    const response = await fetch(`${API_BASE_URL}/api/evaluation/metrics?${searchParams}`, {
      method: 'POST',
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    return response.json();
  },

  /**
   * Compare retrieval strategies (non-streaming, for backward compatibility)
   */
  async compare(params: {
    query: string;
    strategies?: RetrievalStrategy[];
    topK?: number;
    ground_truth?: string;
    useRerank?: boolean;
  }): Promise<{
    query: string;
    strategies: Array<{
      strategy: string;
      results: SearchResult[];
      retrieval_time_ms: number;
      metrics: Record<string, number>;
      rerank: RerankComparison | null;
    }>;
    comparison: Record<string, unknown>;
  }> {
    const body: Record<string, unknown> = {
      query: params.query,
      strategies: params.strategies || [
        'vector_only',
        'hybrid',
        'semantic_chunk',
      ],
      top_k: params.topK || 5,
    };
    if (params.ground_truth) {
      body['ground_truth'] = params.ground_truth;
    }
    if (params.useRerank) {
      body['use_rerank'] = true;
    }

    const response = await fetch(`${API_BASE_URL}/api/evaluation/compare`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    return response.json();
  },

  /**
   * Compare retrieval strategies with SSE streaming progress.
   */
  async *compareStream(params: {
    query: string;
    strategies?: RetrievalStrategy[];
    topK?: number;
    ground_truth?: string;
    useRerank?: boolean;
  }): AsyncGenerator<
    | { type: 'strategy_start'; index: number; total: number; strategy: string; name: string }
    | { type: 'strategy_result'; strategy: string; name: string; results: SearchResult[]; retrieval_time_ms: number; metrics: Record<string, number>; rerank: RerankComparison | null }
    | { type: 'strategy_error'; strategy: string; name: string; message: string }
    | { type: 'complete'; comparison: Record<string, unknown>; strategies: Array<{ strategy: string; results: SearchResult[]; retrieval_time_ms: number; metrics: Record<string, number> }> }
  > {
    const body: Record<string, unknown> = {
      query: params.query,
      strategies: params.strategies || ['vector_only', 'hybrid', 'semantic_chunk'],
      top_k: params.topK || 5,
    };
    if (params.ground_truth) {
      body['ground_truth'] = params.ground_truth;
    }
    if (params.useRerank) {
      body['use_rerank'] = true;
    }

    const response = await fetch(`${API_BASE_URL}/api/evaluation/compare`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error('No response body');
    }

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            yield data as any;
          } catch {
            // Skip invalid JSON
          }
        }
      }
    }
  },

  /**
   * Get available strategies
   */
  async getStrategies(): Promise<{
    strategies: Array<{
      id: string;
      name: string;
      description: string;
    }>;
  }> {
    const response = await fetch(`${API_BASE_URL}/api/evaluation/strategies`);
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    return response.json();
  },
};
