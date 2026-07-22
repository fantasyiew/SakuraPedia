
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { RetrievalStrategy, SearchResult, StreamingMessage, RerankResult, RAGEvaluation } from '../../types';
import { chatApi } from '../../services/api';

interface ChatPanelProps {
  strategy?: RetrievalStrategy;
  onMessageSent?: (message: string) => void;
}

interface ChatMessageItemProps {
  message: StreamingMessage;
  onSelectSource: (source: SearchResult) => void;
}

const STREAM_FLUSH_INTERVAL_MS = 120;

const ChatMessageItem = memo(function ChatMessageItem({
  message,
  onSelectSource,
}: ChatMessageItemProps) {
  return (
    <div className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[80%] ${
          message.role === 'user'
            ? 'message-bubble message-bubble-user'
            : `message-bubble message-bubble-assistant ${message.isStreaming ? 'message-bubble-streaming' : ''}`
        }`}
      >
        <div className="whitespace-pre-wrap message-content">{message.content}</div>
        {message.isStreaming && <span className="streaming-cursor" />}

        {message.isGenerating && (
          <div className="flex items-center gap-2 text-sm text-secondary-500">
            <span className="loading-spinner" />
            <span>AI 正在思考中...</span>
          </div>
        )}

        {message.appliedFilters && !message.isStreaming && (
          <div className="mt-2 pt-2 border-t border-secondary-200 dark:border-secondary-600">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-xs text-secondary-500 mr-1">🔍 已自动过滤：</span>
              {Object.entries(message.appliedFilters).map(([key, values]) => (
                <span key={key} className="text-xs px-1.5 py-0.5 bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 rounded">
                  {key} → {Array.isArray(values) ? values.join('、') : values}
                </span>
              ))}
            </div>
          </div>
        )}

        {message.sources && message.sources.length > 0 && !message.isStreaming && (
          <div className="mt-3 pt-3 border-t border-secondary-200 dark:border-secondary-600">
            <p className="text-xs text-secondary-500 mb-2">📚 参考来源：</p>
            <div className="space-y-1">
              {message.sources.map((source, index) => (
                <button
                  key={`msg-source-${message.id}-${index}-${source.id}`}
                  onClick={() => onSelectSource(source)}
                  className="w-full text-left text-xs bg-secondary-100 dark:bg-secondary-700 rounded px-2 py-1 hover:bg-secondary-200 dark:hover:bg-secondary-600 transition-colors"
                >
                  <span className="font-medium">{index + 1}. {source.metadata.name}</span>
                  <span className="text-secondary-400 ml-2">
                    相关度: {(source.score * 100).toFixed(0)}%
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}

        {message.evaluation && !message.isStreaming && (
          <div className="mt-2 pt-2 border-t border-secondary-200 dark:border-secondary-600">
            <p className="text-xs text-secondary-500">
              ⏱️ 检索耗时: {message.evaluation.retrievalTime}ms ·
               检索相关性: {(message.evaluation.relevanceScore * 100).toFixed(0)}%
            </p>
          </div>
        )}
      </div>
    </div>
  );
});

export function ChatPanel({ strategy = 'hybrid', onMessageSent }: ChatPanelProps) {
  const [messages, setMessages] = useState<StreamingMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSource, setSelectedSource] = useState<SearchResult | null>(null);
  const [showSourcePanel, setShowSourcePanel] = useState(false);
  const [useRerank, setUseRerank] = useState(true);
  const [showRerankPanel, setShowRerankPanel] = useState(false);
  const [useStreaming, setUseStreaming] = useState(true);

  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const streamStateRef = useRef({
    streamId: null as string | null,
    fullText: '',
    publishedText: '',
  });
  const pendingTextRef = useRef('');
  const flushTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const scrollThrottleRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const latestAiMessage = useMemo(
    () => [...messages].reverse().find((m) => m.role === 'assistant' && m.sources && m.sources.length > 0),
    [messages]
  );
  const latestSources = useMemo(() => latestAiMessage?.sources || [], [latestAiMessage]);
  const latestRerankResult = useMemo(() => {
    const msg = [...messages].reverse().find((m) => m.role === 'assistant' && m.rerankResult);
    return msg?.rerankResult || null;
  }, [messages]);

  const scrollToBottom = useCallback((behavior: ScrollBehavior = 'auto') => {
    const container = messagesContainerRef.current;
    if (!container) return;
    if (behavior === 'auto') {
      container.scrollTop = container.scrollHeight;
      return;
    }
    container.scrollTo({ top: container.scrollHeight, behavior });
  }, []);

  const throttledScrollToBottom = useCallback(() => {
    if (scrollThrottleRef.current) return;
    scrollThrottleRef.current = setTimeout(() => {
      scrollThrottleRef.current = null;
      scrollToBottom('auto');
    }, 200);
  }, [scrollToBottom]);

  const clearFlushTimer = useCallback(() => {
    if (flushTimerRef.current) {
      clearTimeout(flushTimerRef.current);
      flushTimerRef.current = null;
    }
  }, []);

  const flushPendingStreamingText = useCallback(() => {
    const { streamId, publishedText } = streamStateRef.current;
    if (!streamId) return;
    const nextText = pendingTextRef.current;
    if (!nextText || nextText === publishedText) return;
    setMessages((prev) =>
      prev.map((msg) => (msg.id === streamId ? { ...msg, content: nextText } : msg))
    );
    streamStateRef.current.publishedText = nextText;
  }, []);

  const scheduleFlush = useCallback(() => {
    if (flushTimerRef.current) return;
    flushTimerRef.current = setTimeout(() => {
      flushTimerRef.current = null;
      flushPendingStreamingText();
    }, STREAM_FLUSH_INTERVAL_MS);
  }, [flushPendingStreamingText]);

  useEffect(() => {
    return () => {
      clearFlushTimer();
      if (scrollThrottleRef.current) {
        clearTimeout(scrollThrottleRef.current);
        scrollThrottleRef.current = null;
      }
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
        abortControllerRef.current = null;
      }
    };
  }, [clearFlushTimer]);

  const handleSelectSource = useCallback((source: SearchResult) => {
    setSelectedSource(source);
    setShowSourcePanel(true);
  }, []);

  const sendQuery = useCallback(async (query: string) => {
    // Abort previous stream if running
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }

    const controller = new AbortController();
    abortControllerRef.current = controller;

    const streamId = `msg_assistant_${Date.now()}`;

    clearFlushTimer();
    streamStateRef.current = {
      streamId,
      fullText: '',
      publishedText: '',
    };
    pendingTextRef.current = '';

    // Add assistant placeholder immediately
    setMessages((prev) => [
      ...prev,
      {
        id: streamId,
        role: 'assistant',
        content: '',
        isStreaming: true,
        isGenerating: false,
        timestamp: new Date(),
      },
    ]);
    setError(null);

    try {
      const stream = chatApi.streamQuery({
        query,
        strategy,
        topK: 5,
        useRerank,
      });

      let sources: SearchResult[] = [];
      let appliedFilters: Record<string, string[]> | null = null;
      let rerankResult: RerankResult | null = null;
      let evaluation: RAGEvaluation = {
        retrievalTime: 0,
        totalResults: 0,
        relevanceScore: 0.85,
        diversityScore: 0.75,
        precision: 0.82,
        recall: 0.78,
        f1Score: 0.8,
        faithfulness: undefined,
        answerRelevancy: undefined,
      };

      for await (const chunk of stream) {
        // Stale-stream guard
        if (abortControllerRef.current !== controller) return;

        if (chunk.type === 'sources') {
          sources = chunk.sources || [];
          continue;
        }

        if (chunk.type === 'filters') {
          appliedFilters = chunk.applied_filters || null;
          continue;
        }

        if (chunk.type === 'rerank') {
          rerankResult = chunk.rerank || null;
          continue;
        }

        if (chunk.type === 'error') {
          setError(chunk.message || '未知错误');
          break;
        }

        if (chunk.type === 'token') {
          streamStateRef.current.fullText += chunk.content || '';
          pendingTextRef.current = streamStateRef.current.fullText;
          scheduleFlush();
          throttledScrollToBottom();
          continue;
        }

        if (chunk.type === 'done') {
          clearFlushTimer();
          if (chunk.evaluation) {
            evaluation = chunk.evaluation;
          }
          const finalContent = chunk.content || streamStateRef.current.fullText;

          // Flush remaining text
          flushPendingStreamingText();

          // Finalize message with sources and evaluation
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === streamId
                ? {
                    ...msg,
                    content: finalContent,
                    isStreaming: false,
                    sources,
                    evaluation,
                    rerankResult: rerankResult || undefined,
                    appliedFilters: appliedFilters || undefined,
                  } as StreamingMessage
                : msg
            )
          );

          streamStateRef.current = { streamId: null, fullText: '', publishedText: '' };
          pendingTextRef.current = '';
          scrollToBottom('auto');
        }
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;

      clearFlushTimer();
      flushPendingStreamingText();
      const errorMessage = err instanceof Error ? err.message : '请求失败，请重试';
      setError(errorMessage);
      const errorContent = `抱歉，发生了错误：${errorMessage}\n\n请确保后端服务正在运行，并且已上传知识库文档。`;

      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === streamId
            ? {
                ...msg,
                content: errorContent,
                isStreaming: false,
              }
            : msg
        )
      );

      streamStateRef.current = { streamId: null, fullText: '', publishedText: '' };
      pendingTextRef.current = '';
    } finally {
      if (abortControllerRef.current === controller) {
        abortControllerRef.current = null;
      }
    }
  }, [clearFlushTimer, flushPendingStreamingText, scheduleFlush, scrollToBottom, strategy, throttledScrollToBottom, useRerank]);

  const sendNonStreamingQuery = useCallback(async (query: string) => {
    const streamId = `msg_assistant_${Date.now()}`;

    setMessages((prev) => [
      ...prev,
      {
        id: streamId,
        role: 'assistant',
        content: '',
        isStreaming: false,
        isGenerating: true,
        timestamp: new Date(),
      },
    ]);
    setError(null);

    try {
      const response = await chatApi.query({
        query,
        strategy,
        topK: 5,
        useRerank,
      });

      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === streamId
            ? {
                ...msg,
                content: response.content,
                isGenerating: false,
                sources: response.sources || [],
                evaluation: response.evaluation,
                rerankResult: response.rerank_result || undefined,
              } as StreamingMessage
            : msg
        )
      );
      scrollToBottom('auto');
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : '请求失败，请重试';
      setError(errorMessage);
      const errorContent = `抱歉，发生了错误：${errorMessage}\n\n请确保后端服务正在运行，并且已上传知识库文档。`;

      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === streamId
            ? {
                ...msg,
                content: errorContent,
                isGenerating: false,
              }
            : msg
        )
      );
    }
  }, [scrollToBottom, strategy, useRerank]);

  const handleSend = useCallback(async () => {
    if (!inputValue.trim() || isLoading) return;

    const userQuery = inputValue.trim();

    const userMessage: StreamingMessage = {
      id: `msg_user_${Date.now()}`,
      role: 'user',
      content: userQuery,
      isStreaming: false,
      isGenerating: false,
      timestamp: new Date(),
    };

    setInputValue('');
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);
    onMessageSent?.(userQuery);
    scrollToBottom('auto');

    try {
      if (useStreaming) {
        await sendQuery(userQuery);
      } else {
        await sendNonStreamingQuery(userQuery);
      }
    } finally {
      setIsLoading(false);
    }
  }, [inputValue, isLoading, onMessageSent, scrollToBottom, sendQuery, sendNonStreamingQuery, useStreaming]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSend();
      }
    },
    [handleSend]
  );

  return (
    <div className="chat-panel-stable relative flex h-full overflow-hidden">
      {/* Main Chat Area */}
      <div className="flex flex-col flex-1 min-w-0 min-h-0 overflow-hidden">
        {/* Header */}
        <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
                💬 AI 问答
              </h2>
              <p className="text-sm text-secondary-500 mt-1">
                基于知识库的智能问答系统
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowSourcePanel(!showSourcePanel)}
                disabled={latestSources.length === 0}
                className={`btn text-sm min-w-[150px] justify-center ${
                  latestSources.length === 0
                    ? 'btn-secondary opacity-60 cursor-not-allowed'
                    : showSourcePanel
                      ? 'btn-primary'
                      : 'btn-secondary'
                }`}
              >
                📄 检索文档 ({latestSources.length})
              </button>
              <button
                onClick={() => {
                  setUseStreaming(!useStreaming);
                }}
                className={`btn text-sm min-w-[120px] justify-center ${
                  useStreaming ? 'btn-primary' : 'btn-secondary'
                }`}
              >
                📡 流式 {useStreaming ? '开' : '关'}
              </button>
              <button
                onClick={() => {
                  setUseRerank(!useRerank);
                  setShowRerankPanel(false);
                }}
                className={`btn text-sm min-w-[100px] justify-center ${
                  useRerank ? 'btn-primary' : 'btn-secondary'
                }`}
              >
                🔄 重排序 {useRerank ? '开' : '关'}
              </button>
              {latestRerankResult && (
                <button
                  onClick={() => setShowRerankPanel(!showRerankPanel)}
                  className={`btn text-sm min-w-[100px] justify-center ${
                    showRerankPanel ? 'btn-primary' : 'btn-secondary'
                  }`}
                >
                  📊 对比面板
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Messages */}
        <div ref={messagesContainerRef} className="chat-messages-container flex-1 min-h-0 overflow-y-scroll overflow-x-hidden p-4 flex flex-col gap-4">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <div className="text-6xl mb-4">🌸</div>
              <h3 className="text-lg font-medium text-secondary-700 dark:text-secondary-300 mb-2">
                欢迎使用SakuraPeida樱花百科
              </h3>
              <p className="text-secondary-500 max-w-md">
                您可以询问关于日本景点的任何问题，例如：
              </p>
              <div className="mt-4 space-y-2">
                {['东京有哪些赏樱地点？', '浅草寺的历史背景是什么？', '秋季去东京有什么推荐？'].map(
                  (suggestion) => (
                    <button
                      key={suggestion}
                      onClick={() => setInputValue(suggestion)}
                      className="block w-full text-left px-4 py-2 text-sm bg-secondary-50 dark:bg-secondary-800 rounded-lg hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
                    >
                      💡 {suggestion}
                    </button>
                  )
                )}
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <ChatMessageItem
                key={message.id}
                message={message}
                onSelectSource={handleSelectSource}
              />
            ))
          )}
        </div>

        {/* Error message */}
        <div
          className={`min-h-10 px-4 py-2 text-sm transition-opacity ${
            error
              ? 'bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 opacity-100'
              : 'opacity-0'
          }`}
        >
          {error ? `⚠️ ${error}` : ' '}
        </div>

        {/* Input */}
        <div className="p-4 border-t border-secondary-200 dark:border-secondary-700">
          <div className="flex gap-2">
            <textarea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="输入您的问题..."
              className="input flex-1 resize-none"
              rows={1}
              disabled={isLoading}
            />
            <button
              onClick={handleSend}
              disabled={!inputValue.trim() || isLoading}
              className="btn btn-primary w-24 shrink-0"
            >
              {isLoading ? (
                <span className="loading-spinner" />
              ) : (
                '发送'
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Source Document Panel - Slide-in Sidebar */}
      {showSourcePanel && latestSources.length > 0 && (
        <div className="absolute right-0 top-0 bottom-0 z-20 w-96 border-l border-secondary-200 dark:border-secondary-700 bg-white dark:bg-secondary-900 flex flex-col animate-slide-in shadow-lg">
          {/* Panel Header */}
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700 flex items-center justify-between">
            <h3 className="font-semibold text-secondary-900 dark:text-secondary-100">
              📄 检索文档详情
            </h3>
            <button
              onClick={() => setShowSourcePanel(false)}
              className="text-secondary-400 hover:text-secondary-600 dark:hover:text-secondary-200"
            >
              ✕
            </button>
          </div>

          {/* Document List or Selected Document */}
          <div className="flex-1 overflow-auto">
            {selectedSource ? (
              /* Selected Document Detail */
              <div className="p-4">
                <button
                  onClick={() => setSelectedSource(null)}
                  className="text-sm text-primary-500 hover:text-primary-600 mb-3"
                >
                  ← 返回列表
                </button>
                
                <div className="space-y-4">
                  {/* Document Header */}
                  <div className="bg-primary-50 dark:bg-primary-900/20 rounded-lg p-3">
                    <h4 className="font-medium text-primary-900 dark:text-primary-100">
                      {selectedSource.metadata.name}
                    </h4>
                    <div className="mt-2 flex flex-wrap gap-2">
                      <span className="text-xs bg-primary-100 dark:bg-primary-800 text-primary-700 dark:text-primary-300 px-2 py-0.5 rounded">
                        相关度: {(selectedSource.score * 100).toFixed(1)}%
                      </span>
                      <span className="text-xs bg-secondary-100 dark:bg-secondary-700 text-secondary-600 dark:text-secondary-400 px-2 py-0.5 rounded">
                        {selectedSource.metadata.content_type === 'summary' ? '摘要' : 
                         selectedSource.metadata.content_type === 'detail' ? '详情' : '详情块'}
                      </span>
                    </div>
                  </div>

                  {/* Metadata */}
                  <div className="space-y-2">
                    {selectedSource.metadata.seasons && (
                      <div className="text-sm">
                        <span className="text-secondary-500">最佳季节：</span>
                        <span className="text-secondary-900 dark:text-secondary-100">{selectedSource.metadata.seasons}</span>
                      </div>
                    )}
                    {selectedSource.metadata.keywords && selectedSource.metadata.keywords.length > 0 && (
                      <div className="text-sm">
                        <span className="text-secondary-500">关键词：</span>
                        <div className="flex flex-wrap gap-1 mt-1">
                          {selectedSource.metadata.keywords.map((kw, i) => (
                            <span key={i} className="text-xs bg-secondary-100 dark:bg-secondary-700 px-2 py-0.5 rounded">
                              {kw}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    {selectedSource.metadata.chunk_index !== undefined && (
                      <div className="text-sm">
                        <span className="text-secondary-500">分块索引：</span>
                        <span className="text-secondary-900 dark:text-secondary-100">{selectedSource.metadata.chunk_index}</span>
                      </div>
                    )}
                  </div>

                  {/* Document Content */}
                  <div>
                    <h5 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-2">
                      📝 文档内容
                    </h5>
                    <div className="bg-secondary-50 dark:bg-secondary-800 rounded-lg p-3 text-sm text-secondary-700 dark:text-secondary-300 whitespace-pre-wrap max-h-96 overflow-auto">
                      {selectedSource.content}
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              /* Document List */
              <div className="p-4 space-y-2">
                {latestSources.map((source, index) => (
                  <button
                    key={`source-${index}-${source.id}`}
                    onClick={() => setSelectedSource(source)}
                    className="w-full text-left p-3 bg-secondary-50 dark:bg-secondary-800 rounded-lg hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1 min-w-0">
                        <h4 className="font-medium text-secondary-900 dark:text-secondary-100 truncate">
                          {index + 1}. {source.metadata.name}
                        </h4>
                        <p className="text-xs text-secondary-500 mt-1 line-clamp-2">
                          {source.content.substring(0, 100)}...
                        </p>
                      </div>
                      <div className="ml-2 flex flex-col items-end">
                        <span className="text-xs font-medium text-primary-500">
                          {(source.score * 100).toFixed(0)}%
                        </span>
                        <span className="text-xs text-secondary-400 mt-1">
                          {source.metadata.content_type === 'summary' ? '摘要' : 
                           source.metadata.content_type === 'detail' ? '详情' : '块'}
                        </span>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Rerank Comparison Panel */}
      {showRerankPanel && latestRerankResult && (
        <div className="absolute right-0 top-0 bottom-0 z-20 w-[480px] border-l border-secondary-200 dark:border-secondary-700 bg-white dark:bg-secondary-900 flex flex-col animate-slide-in shadow-lg">
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700 flex items-center justify-between">
            <h3 className="font-semibold text-secondary-900 dark:text-secondary-100">
              🔄 重排序对比
            </h3>
            <button
              onClick={() => setShowRerankPanel(false)}
              className="text-secondary-400 hover:text-secondary-600 dark:hover:text-secondary-200"
            >
              ✕
            </button>
          </div>

          <div className="flex-1 overflow-auto p-4">
            {/* Model info */}
            <div className="mb-4 text-xs text-secondary-500">
              模型: <span className="font-medium text-secondary-700 dark:text-secondary-300">{latestRerankResult.rerank_model}</span>
              {' · '}耗时: <span className="font-medium text-secondary-700 dark:text-secondary-300">{latestRerankResult.rerank_time_ms.toFixed(0)}ms</span>
              {' · '}候选: {latestRerankResult.original_count} → 最终: {latestRerankResult.top_k}
            </div>

            {/* Comparison table */}
            <div className="space-y-1">
              {/* Header */}
              <div className="grid grid-cols-12 gap-2 text-xs font-medium text-secondary-500 pb-2 border-b border-secondary-200 dark:border-secondary-700">
                <div className="col-span-1">#</div>
                <div className="col-span-5">景点名称</div>
                <div className="col-span-3 text-center">原始排名</div>
                <div className="col-span-3 text-center">重排排名</div>
              </div>

              {/* Rows - sorted by reranked rank */}
              {latestRerankResult.reranked_results.map((item) => {
                const rankChange = item.original_rank - item.reranked_rank;
                const rankArrow = rankChange > 0 ? '↑' : rankChange < 0 ? '↓' : '→';
                const rankColor = rankChange > 0
                  ? 'text-green-500'
                  : rankChange < 0
                    ? 'text-red-500'
                    : 'text-secondary-400';

                return (
                  <div
                    key={`rerank-${item.result.id}`}
                    className="grid grid-cols-12 gap-2 items-center py-2 px-1 text-sm hover:bg-secondary-50 dark:hover:bg-secondary-800 rounded transition-colors"
                  >
                    <div className="col-span-1 text-secondary-400 font-mono text-xs">
                      {item.reranked_rank + 1}
                    </div>
                    <div className="col-span-5 min-w-0">
                      <div className="font-medium text-secondary-900 dark:text-secondary-100 truncate">
                        {item.result.metadata.name}
                      </div>
                      <div className="text-xs text-secondary-400">
                        原始分: {(item.original_score * 100).toFixed(0)}%
                        {' · '}重排分: {(item.reranked_score * 100).toFixed(0)}%
                      </div>
                    </div>
                    <div className="col-span-3 text-center">
                      <span className="inline-block px-2 py-0.5 text-xs rounded bg-secondary-100 dark:bg-secondary-700 text-secondary-600 dark:text-secondary-400">
                        #{item.original_rank + 1}
                      </span>
                    </div>
                    <div className="col-span-3 text-center">
                      <span className={`inline-block px-2 py-0.5 text-xs rounded font-medium ${rankColor}`}>
                        #{item.reranked_rank + 1} {rankArrow}{Math.abs(rankChange)}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
