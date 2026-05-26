import { useState, useCallback, useEffect, useRef } from 'react';
import type { RetrievalStrategy, StrategyConfig, SearchResult, RAGEvaluation } from '../../types';
import { evaluationApi } from '../../services/api';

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
          ...(groundTruth.trim() ? { ground_truth: groundTruth.trim() } : {}),
        });
        if (abort.signal.aborted) return;
        const data: StrategyResultData = {
          strategy: resp.strategy,
          name: strategyNameMap[resp.strategy] || resp.strategy,
          results: resp.results,
          retrievalTimeMs: resp.retrieval_time_ms,
          metrics: resp.metrics,
        };
        resultsRef.current.set(resp.strategy, data);
        setStrategyResults(new Map(resultsRef.current));
      } else {
        const strategiesToRun = strategies.map(s => s.id);
        for await (const event of evaluationApi.compareStream({
          query: searchQuery,
          strategies: strategiesToRun,
          topK: 5,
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
  }, [searchQuery, selectedStrategy, evaluationMode, groundTruth, strategies]);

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
        {activeEvaluation && (
          <div className="p-4 border-b border-secondary-200 dark:border-secondary-700">
            <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">
              指标 ({strategyNameMap[selectedStrategy] || selectedStrategy})
            </h3>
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
                            <div key={r.id} className="p-2 bg-secondary-50 dark:bg-secondary-800/50 rounded text-sm">
                              <div className="flex items-center justify-between">
                                <span className="font-medium text-secondary-800 dark:text-secondary-200">
                                  {i + 1}. {r.metadata.name}
                                </span>
                                <span className="text-xs text-secondary-500">{(r.score * 100).toFixed(0)}%</span>
                              </div>
                              <p className="text-xs text-secondary-500 mt-1 line-clamp-1">{r.content}</p>
                            </div>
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

        {/* Search Results for active strategy */}
        {activeResult && activeResult.results.length > 0 && !isSearching && (
          <div className="p-4">
            <h3 className="text-sm font-medium text-secondary-700 dark:text-secondary-300 mb-3">
              检索结果 ({activeResult.results.length})
            </h3>
            <div className="space-y-3">
              {activeResult.results.map((result, index) => (
                <div key={result.id} className="p-3 bg-secondary-50 dark:bg-secondary-800 rounded-lg">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-lg font-bold text-secondary-400">#{index + 1}</span>
                      <div>
                        <p className="font-medium text-secondary-900 dark:text-secondary-100">{result.metadata.name}</p>
                        <p className="text-xs text-secondary-500">{result.metadata.content_type} · {result.metadata.seasons}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      <div className="w-16 h-2 bg-secondary-200 dark:bg-secondary-700 rounded-full overflow-hidden">
                        <div className="h-full bg-primary-500 rounded-full" style={{ width: `${result.score * 100}%` }} />
                      </div>
                      <span className="text-xs font-medium text-secondary-600 dark:text-secondary-400">
                        {(result.score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  <p className="text-sm text-secondary-600 dark:text-secondary-400 mt-2 line-clamp-2">{result.content}</p>
                  <div className="flex flex-wrap gap-1 mt-2">
                    {result.metadata.keywords.map((keyword) => (
                      <span key={keyword} className="text-xs px-2 py-0.5 bg-secondary-200 dark:bg-secondary-700 rounded">{keyword}</span>
                    ))}
                  </div>
                </div>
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
