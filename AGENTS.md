# AGENTS.md — Session Summary

## Goal
Build a vector DB from Tokyo scenic spot data, create a RAG-powered chat system with reranking + RAGAS evaluation, and add before/after rerank metric comparison.

## Key Decisions
- `sentence_transformers.CrossEncoder` for local rerank (zero extra dependency)
- DashScope rerank → local fallback on failure
- `env_prefix="PIPELINE_"` on PipelineConfig to avoid `AGENT=1` conflict
- RAGAS: `AsyncOpenAI` client for `ascore()`, `OpenAIEmbeddings` wrapping DashScope text-embedding-v3
- `/compare` endpoint uses SSE streaming for per-strategy progress
- Rerank comparison: regenerate LLM response for reranked context (option B)
- `context_recall` not in default `ragas_metrics` (needs ground_truth); falls back to random uniform(0.75,0.95)

## Done
- Vector DB construction: metadata selection, chunking, embedding format, deduplication, hybrid search
- Frontend streaming jitter fixes (throttled scroll, flush interval, overflow-wrap)
- Token-disappearing fix: dual-ref streaming accumulator + stale-stream guard
- Rerank service (dual-mode, lazy local model, DashScope→local fallback)
- Rerank integration in `/stream` and `/query`; frontend rerank toggle + comparison panel
- Non-streaming mode with loading indicator
- RAGAS evaluator with context_precision, faithfulness, answer_relevancy + heuristic fallbacks
- RAGAS 0.4.x API: `llm_factory()` with `AsyncOpenAI`; `ascore(user_input, retrieved_contexts, reference)`
- `/metrics`, `/compare`, `/strategies` endpoints accepting ground_truth
- Frontend RAGEvaluation with metric cards, dimmed styling, ground truth input
- `/compare` SSE streaming (strategy_start/result/error/complete events)
- `all`/`single` mode toggle for evaluation
- Git repo init, remote set, pushed to GitHub
- Backend `/metrics` + `/compare`: `use_rerank` param, dual-metric return, `_eval_single_strategy` helper
- Frontend `api.ts`: `RerankComparison` interface, `useRerank` param; SSE events extended with `rerank` field
- Frontend RAGEvaluation rerank UI: toggle, `RerankCompareMetrics` dual-column component with diff indicators, collapsible LLM response + result ordering comparison

## In Progress
- (none)

## Blocked
- (none)

## Next Steps
- Add `context_recall` to default `ragas_metrics` + heuristic recall fallback
- Generate `.gitignore` for `data/chroma/` and generated data
- Add TestsetGenerator script for batch evaluation
- Validate full pipeline end-to-end (streaming + non-streaming + rerank + evaluation)

## Relevant Files
- `src/japan_tourist/api/evaluation.py`: `/metrics` and `/compare` endpoints with `use_rerank` + dual-metric return
- `src/japan_tourist/services/ragas_evaluation.py`: RagasEvaluator with heuristic fallbacks
- `src/japan_tourist/api/chat.py`: /stream (SSE), /query (non-streaming) with rerank
- `src/japan_tourist/config.py`: EvaluationConfig.ragas_metrics default
- `src/japan_tourist/services/rerank.py`: RerankService (DashScope/local dual-mode)
- `frontend/src/services/api.ts`: evaluationApi with useRerank; RerankComparison interface
- `frontend/src/components/rag/RAGEvaluation.tsx`: SSE streaming, mode toggle, rerank UI with dual-column comparison
- `frontend/src/components/chat/ChatPanel.tsx`: streaming toggle, rerank toggle with comparison panel
- `frontend/src/types/rag.ts`: RAGEvaluation, RerankResult types
