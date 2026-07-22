import { useState, useCallback, useEffect, useRef } from 'react';
import type { RetrievalStrategy, StrategyConfig, SearchResult, RAGEvaluation } from '../../types';
import { evaluationApi } from '../../services/api';
import type { RerankComparison } from '../../services/api';

const DEFAULT_STRATEGIES: StrategyConfig[] = [
  { id: 'vector_only', name: '纯向量检索', description: '仅使用向量相似度进行检索，适合语义匹配场景' },
  { id: 'keyword_only', name: '关键词检索', description: '仅使用关键词匹配，适合精确查询场景' },
  { id: 'hybrid', name: '混合检索', description: '结合向量和关键词检索，平衡语义和精确匹配' },
  { id: 'semantic_chunk', name: '语义分块检索', description: '对长文档进行语义切分后检索，提高检索精度' },
  { id: 'metadata_filtered', name: '元数据过滤检索', description: '先按元数据过滤，再进行向量检索' },
];

interface StrategyResultData {
  strategy: string;
  name: string;
  results: SearchResult[];
  retrievalTimeMs: number;
  metrics: Record<string, number>;
  error?: string;
  rerank?: RerankComparison | null;
}

function evalFromResult(r: StrategyResultData): RAGEvaluation {
  return {
    retrievalTime: Math.round(r.retrievalTimeMs),
    totalResults: r.results.length,
    relevanceScore: r.metrics['relevance_score'] ?? 0,
    diversityScore: r.metrics['diversity_score'] ?? 0,
    precision: r.metrics['precision'] ?? 0,
    recall: r.metrics['recall'] ?? 0,
    f1Score: r.metrics['f1_score'] ?? 0,
    faithfulness: 'faithfulness' in r.metrics ? r.metrics['faithfulness'] as number | undefined : undefined,
    answerRelevancy: 'answer_relevancy' in r.metrics ? r.metrics['answer_relevancy'] as number | undefined : undefined,
  };
}

interface RAGEvaluationPanelProps {
  onStrategyChange?: (strategy: RetrievalStrategy) => void;
}

type EvalMode = 'all' | 'single';

export function RAGEvaluationPanel({ onStrategyChange }: RAGEvaluationPanelProps) {
  const [selectedStrategy, setSelectedStrategy] = useState<RetrievalStrategy>('hybrid');
  const [evaluationMode, setEvaluationMode] = useState<EvalMode>('single');
  const [searchQuery, setSearchQuery] = useState('');
  const [groundTruth, setGroundTruth] = useState('');
  const [useRerank, setUseRerank] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [strategies, setStrategies] = useState<StrategyConfig[]>(DEFAULT_STRATEGIES);

  const [progressIndex, setProgressIndex] = useState(0);
  const [progressTotal, setProgressTotal] = useState(0);
  const [currentStrategyName, setCurrentStrategyName] = useState('');
  const [strategyResults, setStrategyResults] = useState<Map<string, StrategyResultData>>(new Map());
  const [comparisonResult, setComparisonResult] = useState<Record<string, unknown> | null>(null);

  const resultsRef = useRef<Map<string, StrategyResultData>>(new Map());
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    let cancelled = false;
    evaluationApi.getStrategies().then((res) => {
      if (!cancelled && res.strategies?.length > 0) {
        setStrategies(res.strategies.map((s) => ({
          id: s.id as RetrievalStrategy,
          name: s.name,
          description: s.description,
        })));
      }
    }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const handleStrategySelect = useCallback(
    (strategy: RetrievalStrategy) => {
      setSelectedStrategy(strategy);
      onStrategyChange?.(strategy);
    },
    [onStrategyChange]
  );

  const handleSearch = useCallback(async () => {
    if (!searchQuery.trim()) return;

    abortRef.current?.abort();
    const abort = new AbortController();
    abortRef.current = abort;

    setIsSearching(true);
    setError(null);
    setComparisonResult(null);
    resultsRef.current = new Map();
    setStrategyResults(new Map());
    setProgressIndex(0);
    setProgressTotal(0);
    setCurrentStrategyName('');

    try {
      if (evaluationMode === 'single') {
        const resp = await evaluationApi.metrics({
          query: searchQuery,
          strategy: selectedStrategy,
          topK: 5,
          useRerank,
          ...(groundTruth.trim() ? { ground_truth: groundTruth.trim() } : {}),
        });
        if (abort.signal.aborted) return;
        const data: StrategyResultData = {
          strategy: resp.strategy,
          name: strategyNameMap[resp.strategy] || resp.strategy,
          results: resp.results,
          retrievalTimeMs: resp.retrieval_time_ms,
          metrics: resp.metrics,
          rerank: resp.rerank,
        };
        resultsRef.current.set(resp.strategy, data);
        setStrategyResults(new Map(resultsRef.current));
      } else {
        const strategiesToRun = strategies.map(s => s.id);
        for await (const event of evaluationApi.compareStream({
          query: searchQuery,
          strategies: strategiesToRun,
          topK: 5,
          useRerank,
          ...(groundTruth.trim() ? { ground_truth: groundTruth.trim() } : {}),
        })) {
          if (abort.signal.aborted) break;

          if (event.type === 'strategy_start') {
            setProgressIndex(event.index);
            setProgressTotal(event.total);
            setCurrentStrategyName(event.name);
          } else if (event.type === 'strategy_result') {
            const data: StrategyResultData = {
              strategy: event.strategy,
              name: event.name,
              results: event.results,
              retrievalTimeMs: event.retrieval_time_ms,
              metrics: event.metrics,
              rerank: event.rerank,
            };
            resultsRef.current.set(event.strategy, data);
            setStrategyResults(new Map(resultsRef.current));
          } else if (event.type === 'strategy_error') {
            const data: StrategyResultData = {
              strategy: event.strategy,
              name: event.name,
              results: [],
              retrievalTimeMs: 0,
              metrics: {},
              error: event.message,
            };
            resultsRef.current.set(event.strategy, data);
            setStrategyResults(new Map(resultsRef.current));
          } else if (event.type === 'complete') {
            setComparisonResult(event.comparison);
          }
        }
      }
    } catch (err) {
      if (!abort.signal.aborted) {
        const message = err instanceof Error ? err.message : '评估请求失败';
        setError(message);
      }
    } finally {
      if (!abort.signal.aborted) {
        setIsSearching(false);
        setCurrentStrategyName('');
      }
    }
  }, [searchQuery, selectedStrategy, evaluationMode, groundTruth, useRerank, strategies]);

  const activeResult = strategyResults.get(selectedStrategy);
  const activeEvaluation = activeResult ? evalFromResult(activeResult) : null;

  const progressPercent = progressTotal > 0 ? Math.round(((progressIndex + 1) / progressTotal) * 100) : 0;

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-secondary-200 dark:border-secondary-700 flex-shrink-0">
        <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">RAG 评估</h2>
        <p className="text-sm text-secondary-500 mt-1">选择检索策略，查看评估指标</p>
      </div>

      {/* Scrollable Content */}
      <div className="flex-1 overflow-y-auto min-h-0">
        {/* Mode Toggle */}
        <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
          <div className="inline-flex bg-secondary-100 dark:bg-secondary-800 rounded-lg p-0.5">
            <button
              onClick={() => setEvaluationMode('single')}
              className={`px-4 py-1.5 text-sm font-medium rounded-md transition-all ${
                evaluationMode === 'single'
                  ? 'bg-white dark:bg-secondary-700 text-primary-600 dark:text-primary-400 shadow-sm'
                  : 'text-secondary-600 dark:text-secondary-400 hover:text-secondary-800 dark:hover:text-secondary-200'
              }`}
            >
              单个策略
            </button>
            <button
              onClick={() => setEvaluationMode('all')}
              className={`px-4 py-1.5 text-sm font-medium rounded-md transition-all ${
                evaluationMode === 'all'
                  ? 'bg-white dark:bg-secondary-700 text-primary-600 dark:text-primary-400 shadow-sm'
                  : 'text-secondary-600 dark:text-secondary-400 hover:text-secondary-800 dark:hover:text-secondary-200'
              }`}
            >
              全部策略
            </button>
          </div>
        </div>

        {/* Strategy Selection */}
        <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
          <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">检索策略</h3>
          <div className="grid grid-cols-1 gap-2">
            {strategies.map((strategy) => (
              <button
                key={strategy.id}
                onClick={() => !isSearching && handleStrategySelect(strategy.id)}
                className={`text-left p-3 rounded-lg border transition-all ${
                  selectedStrategy === strategy.id
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                    : 'border-secondary-200 dark:border-secondary-700 hover:border-primary-300'
                } ${isSearching ? 'opacity-60 cursor-not-allowed' : ''}`}
              >
                <div className="flex items-center gap-2">
                  <span className={`w-3 h-3 rounded-full ${selectedStrategy === strategy.id ? 'bg-primary-500' : 'bg-secondary-300 dark:bg-secondary-600'}`} />
                  <span className="font-medium text-secondary-900 dark:text-secondary-100">{strategy.name}</span>
                  {strategyResults.has(strategy.id) && !strategyResults.get(strategy.id)?.error && (
                    <span className="text-xs px-1.5 py-0.5 bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 rounded">完成</span>
                  )}
                  {strategyResults.get(strategy.id)?.error && (
                    <span className="text-xs px-1.5 py-0.5 bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 rounded">失败</span>
                  )}
                </div>
                <p className="text-xs text-secondary-500 mt-1 ml-5">{strategy.description}</p>
              </button>
            ))}
          </div>
        </div>

        {/* Search Input */}
        <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
          <div className="flex gap-2">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="输入测试查询..."
              className="input flex-1"
              disabled={isSearching}
            />
            <button
              onClick={handleSearch}
              disabled={!searchQuery.trim() || isSearching}
              className="btn btn-primary"
            >
              {isSearching ? <span className="loading-spinner" /> : '评估'}
            </button>
          </div>
        </div>

        {/* Rerank Toggle */}
        <div className="px-4 py-2 border-b border-secondary-200 dark:border-secondary-700">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={useRerank}
              onChange={(e) => setUseRerank(e.target.checked)}
              disabled={isSearching}
              className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
            />
            <span className="text-sm text-secondary-700 dark:text-secondary-300">
              比较重排序效果 (Before/After Rerank)
            </span>
          </label>
        </div>

        {/* Ground Truth Input */}
        <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
          <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-2">参考答案（可选，用于完整 RAGAS 评估）</h3>
          <textarea
            value={groundTruth}
            onChange={(e) => setGroundTruth(e.target.value)}
            placeholder="输入参考答案以启用 context_recall 等完整指标..."
            className="input w-full text-sm resize-none"
            rows={2}
            disabled={isSearching}
          />
        </div>

        {/* Progress Bar (all mode only) */}
        {isSearching && evaluationMode === 'all' && (
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700 bg-blue-50 dark:bg-blue-900/10">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-blue-700 dark:text-blue-400">
                正在评估: {currentStrategyName}
              </span>
              <span className="text-xs text-blue-500">
                {Math.min(progressIndex + 1, progressTotal)} / {progressTotal}
              </span>
            </div>
            <div className="w-full bg-blue-200 dark:bg-blue-800 rounded-full h-2">
              <div
                className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="p-4 border-b border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20">
            <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
          </div>
        )}

        {/* Comparison Summary (all mode only) */}
        {evaluationMode === 'all' && comparisonResult && (
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700 bg-indigo-50 dark:bg-indigo-900/10">
            <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">对比总结</h3>
            <div className="flex flex-wrap gap-2 mb-2">
              {(comparisonResult['best_for_speed'] as string) && (
                <span className="text-xs px-2 py-1 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 rounded-full">
                  最快: {strategyNameMap[comparisonResult['best_for_speed'] as string] || (comparisonResult['best_for_speed'] as string)}
                </span>
              )}
              {(comparisonResult['best_for_relevance'] as string) && (
                <span className="text-xs px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 rounded-full">
                  最相关: {strategyNameMap[comparisonResult['best_for_relevance'] as string] || (comparisonResult['best_for_relevance'] as string)}
                </span>
              )}
              {(comparisonResult['best_for_diversity'] as string) && (
                <span className="text-xs px-2 py-1 bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400 rounded-full">
                  最多样: {strategyNameMap[comparisonResult['best_for_diversity'] as string] || (comparisonResult['best_for_diversity'] as string)}
                </span>
              )}
            </div>
            {(comparisonResult['recommendation'] as string) && (
              <p className="text-sm text-secondary-600 dark:text-secondary-400">{comparisonResult['recommendation'] as string}</p>
            )}
          </div>
        )}

        {/* Active Strategy Metrics */}
        {activeResult && (
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
            <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">
              指标 ({strategyNameMap[selectedStrategy] || selectedStrategy})
            </h3>
            {activeResult.rerank ? (
              <div className="flex flex-col gap-4">
                <RerankCompareMetrics result={activeResult} />
                <details className="group">
                  <summary className="text-xs text-secondary-500 cursor-pointer hover:text-secondary-700 dark:hover:text-secondary-300">
                    查看 LLM 响应对比
                  </summary>
                  <div className="mt-2 grid grid-cols-2 gap-3">
                    <div>
                      <p className="text-xs font-medium text-secondary-500 mb-1">原始回答</p>
                      <p className="text-sm text-secondary-700 dark:text-secondary-300 bg-secondary-50 dark:bg-secondary-800 p-2 rounded whitespace-pre-wrap">{activeResult.rerank.original_response}</p>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-secondary-500 mb-1">重排序后回答</p>
                      <p className="text-sm text-secondary-700 dark:text-secondary-300 bg-secondary-50 dark:bg-secondary-800 p-2 rounded whitespace-pre-wrap">{activeResult.rerank.reranked_response}</p>
                    </div>
                  </div>
                </details>
                <details className="group">
                  <summary className="text-xs text-secondary-500 cursor-pointer hover:text-secondary-700 dark:hover:text-secondary-300">
                    查看检索结果对比
                  </summary>
                  <div className="mt-2 grid grid-cols-2 gap-3">
                    <div>
                      <p className="text-xs font-medium text-secondary-500 mb-2">原始排序</p>
                      {activeResult.rerank.original_results.map((r, i) => (
                        <ResultDetail key={r.id} result={r} index={i} />
                      ))}
                    </div>
                    <div>
                      <p className="text-xs font-medium text-secondary-500 mb-2">重排序后</p>
                      {activeResult.rerank.reranked_results.map((r, i) => (
                        <ResultDetail key={r.id} result={r} index={i} />
                      ))}
                    </div>
                  </div>
                </details>
              </div>
            ) : activeEvaluation ? (
              <div className="grid grid-cols-2 gap-3">
                <MetricCard label="检索耗时" value={`${activeEvaluation.retrievalTime}ms`} />
                <MetricCard label="结果数量" value={activeEvaluation.totalResults.toString()} />
                <MetricCard label="检索相关性" value={`${(activeEvaluation.relevanceScore * 100).toFixed(1)}%`} color="green" />
                <MetricCard label="多样性" value={`${(activeEvaluation.diversityScore * 100).toFixed(1)}%`} color="blue" />
                <MetricCard label="精确率" value={`${(activeEvaluation.precision * 100).toFixed(1)}%`} color="yellow" />
                <MetricCard label="召回率" value={`${(activeEvaluation.recall * 100).toFixed(1)}%`} color="orange" />
                <MetricCard label="F1分数" value={`${(activeEvaluation.f1Score * 100).toFixed(1)}%`} color="red" />
                <MetricCard label="忠实度" value={`${((activeEvaluation.faithfulness ?? 0) * 100).toFixed(1)}%`} color="teal" dimmed={activeEvaluation.faithfulness === undefined || activeEvaluation.faithfulness === 0} />
                <MetricCard label="答案相关性" value={`${((activeEvaluation.answerRelevancy ?? 0) * 100).toFixed(1)}%`} color="indigo" dimmed={activeEvaluation.answerRelevancy === undefined || activeEvaluation.answerRelevancy === 0} />
              </div>
            ) : null}
          </div>
        )}

        {/* All Strategy Results - collapsible panels (all mode only) */}
        {evaluationMode === 'all' && strategyResults.size > 0 && (
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
            <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">全部策略结果</h3>
            <div className="space-y-3">
              {Array.from(strategyResults.entries()).map(([stratId, data]) => (
                <details key={stratId} className="group" open={stratId === selectedStrategy}>
                  <summary className="flex items-center justify-between p-2 bg-secondary-50 dark:bg-secondary-800 rounded-lg cursor-pointer hover:bg-secondary-100 dark:hover:bg-secondary-700">
                    <div className="flex items-center gap-2">
                      <span className={`w-2 h-2 rounded-full ${data.error ? 'bg-red-500' : 'bg-green-500'}`} />
                      <span className="font-medium text-sm text-secondary-900 dark:text-secondary-100">{data.name}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      {!data.error && data.metrics['relevance_score'] != null && (
                        <span className="text-xs text-secondary-500">
                          相关: {(data.metrics['relevance_score'] * 100).toFixed(0)}%
                        </span>
                      )}
                      <span className="text-xs text-secondary-400">{data.error ? '失败' : `${data.results.length}条结果`}</span>
                    </div>
                  </summary>
                  <div className="mt-3 pl-2">
                    {data.error ? (
                      <p className="text-sm text-red-500">{data.error}</p>
                    ) : data.rerank ? (
                      <>
                        <RerankCompareMetrics result={data} />
                        <details className="group mt-3">
                          <summary className="text-xs text-secondary-500 cursor-pointer hover:text-secondary-700 dark:hover:text-secondary-300 mb-2">
                            查看检索结果对比
                          </summary>
                          <div className="grid grid-cols-2 gap-3">
                            <div>
                              <p className="text-xs font-medium text-secondary-500 mb-2">原始排序</p>
                              {data.rerank.original_results.map((r, i) => (
                                <ResultDetail key={r.id} result={r} index={i} />
                              ))}
                            </div>
                            <div>
                              <p className="text-xs font-medium text-secondary-500 mb-2">重排序后</p>
                              {data.rerank.reranked_results.map((r, i) => (
                                <ResultDetail key={r.id} result={r} index={i} />
                              ))}
                            </div>
                          </div>
                        </details>
                      </>
                    ) : (
                      <>
                        <div className="grid grid-cols-3 gap-2 mb-4">
                          <MetricCard label="检索耗时" value={`${data.retrievalTimeMs.toFixed(0)}ms`} />
                          <MetricCard label="检索相关性" value={`${((data.metrics['relevance_score'] ?? 0) * 100).toFixed(1)}%`} color="green" />
                          <MetricCard label="多样性" value={`${((data.metrics['diversity_score'] ?? 0) * 100).toFixed(1)}%`} color="blue" />
                          <MetricCard label="精确率" value={`${((data.metrics['precision'] ?? 0) * 100).toFixed(1)}%`} color="yellow" />
                          <MetricCard label="召回率" value={`${((data.metrics['recall'] ?? 0) * 100).toFixed(1)}%`} color="orange" />
                          <MetricCard label="F1分数" value={`${((data.metrics['f1_score'] ?? 0) * 100).toFixed(1)}%`} color="red" />
                          <MetricCard label="忠实度" value={`${((data.metrics['faithfulness'] ?? 0) * 100).toFixed(1)}%`} color="teal" dimmed={!data.metrics['faithfulness']} />
                          <MetricCard label="答案相关性" value={`${((data.metrics['answer_relevancy'] ?? 0) * 100).toFixed(1)}%`} color="indigo" dimmed={!data.metrics['answer_relevancy']} />
                          <MetricCard label="结果数量" value={data.results.length.toString()} />
                        </div>
                        <div className="space-y-2">
                          {data.results.map((r, i) => (
                            <ResultDetail key={r.id} result={r} index={i} />
                          ))}
                        </div>
                      </>
                    )}
                  </div>
                </details>
              ))}
            </div>
          </div>
        )}


      </div>
    </div>
  );
}

const strategyNameMap: Record<string, string> = {
  vector_only: '纯向量检索',
  keyword_only: '关键词检索',
  hybrid: '混合检索',
  semantic_chunk: '语义分块检索',
  metadata_filtered: '元数据过滤检索',
};

function ResultDetail({ result, index }: { result: SearchResult; index: number }) {
  const meta = result.metadata;
  return (
    <details className="p-2 bg-secondary-50 dark:bg-secondary-800/50 rounded mb-1 text-sm group">
      <summary className="cursor-pointer flex items-center justify-between [&::-webkit-details-marker]:hidden">
        <div>
          <span className="font-medium text-secondary-800 dark:text-secondary-200">
            {index + 1}. {meta.name}
          </span>
          {meta.content_type && (
            <p className="text-xs text-secondary-400 mt-0.5">{meta.content_type}</p>
          )}
        </div>
        <span className="text-xs text-secondary-500 shrink-0 ml-2">
          {(result.score * 100).toFixed(0)}%
          <span className="ml-1 inline-block transition-transform group-open:rotate-180">▾</span>
        </span>
      </summary>
      <div className="mt-2 pt-2 border-t border-secondary-200 dark:border-secondary-700 space-y-2">
        <div className="flex items-center gap-2">
          <div className="flex-1 h-1.5 bg-secondary-200 dark:bg-secondary-700 rounded-full overflow-hidden">
            <div className="h-full bg-primary-500 rounded-full" style={{ width: `${result.score * 100}%` }} />
          </div>
          <span className="text-xs font-medium text-secondary-600 dark:text-secondary-400 min-w-[3em] text-right">
            {(result.score * 100).toFixed(0)}%
          </span>
        </div>
        <p className="text-sm text-secondary-600 dark:text-secondary-400 whitespace-pre-wrap">{result.content}</p>
        <div className="text-xs text-secondary-500 space-y-1 pt-1 border-t border-secondary-200 dark:border-secondary-700">
          {meta.keywords?.length > 0 && (
            <div className="flex items-start gap-1 flex-wrap">
              <span className="font-medium text-secondary-600 whitespace-nowrap">关键词:</span>
              {meta.keywords.map((k: string) => (
                <span key={k} className="px-1.5 py-0.5 bg-secondary-200 dark:bg-secondary-700 rounded text-xs">{k}</span>
              ))}
            </div>
          )}
          {meta.seasons && <div><span className="font-medium text-secondary-600">季节:</span> {meta.seasons}</div>}
          {meta.nearby?.length > 0 && <div><span className="font-medium text-secondary-600">附近:</span> {meta.nearby.join('、')}</div>}
          {meta.address && <div><span className="font-medium text-secondary-600">地址:</span> {meta.address}</div>}
        </div>
      </div>
    </details>
  );
}

function RerankCompareMetrics({ result }: { result: StrategyResultData }) {
  if (!result.rerank) return null;
  const orig = result.rerank.original_metrics;
  const rerank = result.rerank.reranked_metrics;
  if (!orig || !rerank) return null;
  const labels: { key: string; label: string; color: string }[] = [
    { key: 'relevance_score', label: '检索相关性', color: 'green' },
    { key: 'diversity_score', label: '多样性', color: 'blue' },
    { key: 'precision', label: '精确率', color: 'yellow' },
    { key: 'recall', label: '召回率', color: 'orange' },
    { key: 'f1_score', label: 'F1分数', color: 'red' },
    { key: 'faithfulness', label: '忠实度', color: 'teal' },
    { key: 'answer_relevancy', label: '答案相关性', color: 'indigo' },
  ];
  return (
    <>
      <div className="grid grid-cols-2 gap-4 mb-3">
        <div>
          <p className="text-xs font-medium text-secondary-500 mb-2 text-center">原始</p>
          <div className="grid grid-cols-2 gap-2">
            {labels.map(({ key, label, color }) => {
              const ov = orig[key];
              if (ov == null) return null;
              return (
                <MetricCard
                  key={key}
                  label={label}
                  value={`${(ov * 100).toFixed(1)}%`}
                  color={color}
                  dimmed={ov === 0}
                />
              );
            })}
          </div>
        </div>
        <div>
          <p className="text-xs font-medium text-secondary-500 mb-2 text-center">重排序后</p>
          <div className="grid grid-cols-2 gap-2">
            {labels.map(({ key, label, color }) => {
              const rv = rerank[key];
              if (rv == null) return null;
              return (
                <MetricCard
                  key={key}
                  label={label}
                  value={`${(rv * 100).toFixed(1)}%`}
                  color={color}
                  dimmed={rv === 0}
                />
              );
            })}
          </div>
        </div>
      </div>
      <div className="flex flex-wrap gap-1 mb-2">
        {labels.map(({ key, label }) => {
          const ov = orig[key];
          const rv = rerank[key];
          if (ov == null || rv == null) return null;
          const diff = rv - ov;
          const absDiff = Math.abs(diff);
          if (absDiff < 0.001) return null;
          const arrow = diff > 0 ? '↑' : '↓';
          const color = diff > 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400';
          return (
            <span key={key} className={`text-xs px-1.5 py-0.5 rounded bg-secondary-100 dark:bg-secondary-800 ${color}`}>
              {label} {arrow} {(absDiff * 100).toFixed(1)}%
            </span>
          );
        })}
      </div>
    </>
  );
}

function MetricCard({ label, value, color = 'default', dimmed = false }: {
  label: string;
  value: string;
  color?: string;
  dimmed?: boolean;
}) {
  const colorClasses: Record<string, string> = {
    default: 'bg-secondary-100 dark:bg-secondary-800',
    green: 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400',
    blue: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400',
    purple: 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400',
    yellow: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400',
    orange: 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-400',
    red: 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400',
    teal: 'bg-teal-100 dark:bg-teal-900/30 text-teal-700 dark:text-teal-400',
    indigo: 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-400',
  };

  return (
    <div className={`p-2 rounded-lg ${colorClasses[color] || colorClasses['default']} ${dimmed ? 'opacity-50' : ''}`}>
      <p className="text-xs text-secondary-500 dark:text-secondary-400">{label}</p>
      <p className="text-lg font-semibold">{value}</p>
    </div>
  );
}
