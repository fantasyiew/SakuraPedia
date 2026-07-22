"""
Chat API endpoints for AI-powered Q&A.

Provides streaming chat responses with RAG-based retrieval.
"""

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_community.chat_models import ChatTongyi
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from src.japan_tourist.config import get_config
from src.japan_tourist.models.document import SearchResult
from src.japan_tourist.services.shared import get_reranker, get_vector_store
from src.japan_tourist.services.vector_store import RetrievalStrategy

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Chat request model."""

    query: str = Field(..., description="User query")
    session_id: str | None = Field(None, description="Session ID for context")
    strategy: RetrievalStrategy = Field(
        default=RetrievalStrategy.HYBRID,
        description="Retrieval strategy to use",
    )
    top_k: int = Field(default=5, description="Number of documents to retrieve")
    use_rerank: bool = Field(default=True, description="Enable reranking of search results")


class ChatMessage(BaseModel):
    """Single chat message."""

    id: str
    role: str  # "user" or "assistant"
    content: str
    timestamp: float
    sources: list[SearchResult] | None = None
    evaluation: dict[str, Any] | None = None
    rerank_result: dict[str, Any] | None = None


class RAGEvaluation(BaseModel):
    """RAG evaluation metrics."""

    retrieval_time_ms: float
    total_results: int
    relevance_score: float
    diversity_score: float
    precision: float
    recall: float
    f1_score: float
    faithfulness: float | None = None
    answer_relevancy: float | None = None


@router.post("/query")
async def chat_query(request: ChatRequest) -> ChatMessage:
    """
    Process a chat query and return AI response.

    This is a non-streaming version for simple use cases.
    Supports optional reranking via use_rerank parameter.
    """
    start_time = time.time()
    vector_store = get_vector_store()

    config = get_config()
    rerank_enabled = request.use_rerank and config.reranker.enabled
    candidate_k = (
        request.top_k * config.reranker.candidate_multiplier if rerank_enabled else request.top_k
    )

    # Retrieve relevant documents
    results = await vector_store.search(
        query=request.query,
        strategy=request.strategy,
        top_k=candidate_k,
    )

    # Rerank if enabled
    display_results = results
    rerank_data = None
    if rerank_enabled and results:
        reranker = get_reranker()
        rerank_result = await reranker.rerank(
            query=request.query,
            results=results,
            top_k=request.top_k,
        )
        display_results = [r.result for r in rerank_result.reranked_results[: request.top_k]]
        rerank_data = rerank_result.model_dump()

    retrieval_time = (time.time() - start_time) * 1000

    # Generate response using Qwen LLM
    response_content = _generate_llm_response(request.query, display_results)

    # Calculate evaluation metrics
    evaluation = await _calculate_evaluation(
        display_results,
        retrieval_time,
        query=request.query,
        response=response_content,
    )

    return ChatMessage(
        id=f"msg_{uuid.uuid4().hex[:8]}",
        role="assistant",
        content=response_content,
        timestamp=time.time(),
        sources=display_results[:3],
        evaluation=evaluation.model_dump(),
        rerank_result=rerank_data,
    )


@router.post("/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    """
    Process a chat query with streaming response.

    Returns tokens as they are generated.
    Supports optional reranking via use_rerank parameter.
    """
    start_time = time.time()

    try:
        vector_store = get_vector_store()

        # Determine candidate count: if reranking is enabled, fetch more candidates
        config = get_config()
        rerank_enabled = request.use_rerank and config.reranker.enabled

        candidate_k = (
            request.top_k * config.reranker.candidate_multiplier
            if rerank_enabled
            else request.top_k
        )

        # Retrieve relevant documents first (with extra candidates if reranking)
        results = await vector_store.search(
            query=request.query,
            strategy=request.strategy,
            top_k=candidate_k,
        )

        # Capture auto-extracted metadata filters (if metadata_filtered strategy)
        applied_filters = getattr(vector_store, "_last_applied_filters", None)

        retrieval_time = (time.time() - start_time) * 1000
        logger.info(
            f"Retrieved {len(results)} documents in {retrieval_time:.0f}ms (candidate_k={candidate_k}, rerank={rerank_enabled})"
        )

        # Rerank if enabled and we have results
        rerank_result = None
        display_results = results
        if rerank_enabled and results:
            reranker = get_reranker()
            rerank_result = await reranker.rerank(
                query=request.query,
                results=results,
                top_k=request.top_k,
            )
            # Use reranked results for display and LLM context
            display_results = [r.result for r in rerank_result.reranked_results[: request.top_k]]
            logger.info(
                f"Reranked {rerank_result.original_count} → {len(display_results)} results "
                f"in {rerank_result.rerank_time_ms:.0f}ms (model={rerank_result.rerank_model})"
            )

        # Generate streaming response
        async def generate():
            """Generate streaming response."""
            try:
                # Send auto-extracted metadata filters if any
                if applied_filters:
                    filters_data = {
                        "type": "filters",
                        "applied_filters": applied_filters,
                    }
                    yield f"data: {json.dumps(filters_data, ensure_ascii=False)}\n\n"

                # Send sources first (from display_results)
                sources_data = {
                    "type": "sources",
                    "sources": [r.model_dump() for r in display_results[:3]],
                }
                yield f"data: {json.dumps(sources_data, ensure_ascii=False)}\n\n"

                # Send rerank comparison data if reranking was performed
                if rerank_result is not None:
                    rerank_data = {
                        "type": "rerank",
                        "rerank": rerank_result.model_dump(),
                    }
                    yield f"data: {json.dumps(rerank_data, ensure_ascii=False)}\n\n"

                # Check if we have DashScope API key for real streaming
                api_key = os.getenv("DASHSCOPE_API_KEY")

                if api_key:
                    # Use real LLM streaming
                    logger.info("Using real LLM streaming")
                    token_count = 0
                    full_content = ""
                    async for chunk in _stream_llm_response(request.query, display_results):
                        if chunk.get("type") == "token":
                            full_content += chunk.get("content", "")
                        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                        token_count += 1

                    # Send completion with evaluation
                    evaluation = await _calculate_evaluation(
                        display_results,
                        retrieval_time,
                        query=request.query,
                        response=full_content,
                    )
                    completion = {
                        "type": "done",
                        "content": full_content,
                        "total_tokens": token_count,
                        "evaluation": evaluation.model_dump(),
                    }
                    yield f"data: {json.dumps(completion, ensure_ascii=False)}\n\n"
                else:
                    # Fall back to mock streaming (faster for testing)
                    logger.info("Using mock streaming (no DASHSCOPE_API_KEY)")
                    response_text = _generate_mock_response(request.query, display_results)
                    words = list(response_text)

                    for i, char in enumerate(words):
                        chunk = {"type": "token", "content": char, "index": i}
                        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                        await asyncio.sleep(0.01)  # Faster typing speed

                    # Send completion with evaluation
                    evaluation = await _calculate_evaluation(
                        display_results,
                        retrieval_time,
                        query=request.query,
                        response=response_text,
                    )
                    completion = {
                        "type": "done",
                        "content": response_text,
                        "total_tokens": len(words),
                        "evaluation": evaluation.model_dump(),
                    }
                    yield f"data: {json.dumps(completion, ensure_ascii=False)}\n\n"

                logger.info(f"Streaming completed for query: {request.query}")
            except Exception as e:
                logger.error(f"Error in streaming response generation: {e}", exc_info=True)
                error_data = {
                    "type": "error",
                    "message": f"生成响应时出错: {str(e)}",
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable nginx buffering
            },
        )
    except Exception as e:
        logger.error(f"Error in chat_stream endpoint: {e}", exc_info=True)

        # Return an error response
        async def error_generate():
            error_data = {
                "type": "error",
                "message": f"检索文档时出错: {str(e)}",
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            error_generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )


async def _stream_llm_response(query: str, results: list[SearchResult]):
    """
    Stream LLM response token by token.

    Yields chunks with type 'token' for each token generated.
    """
    # Get API key
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError("DASHSCOPE_API_KEY not set")

    # Build context from search results
    context_parts = []
    for i, r in enumerate(results[:5], 1):
        name = r.metadata.get("name", "未知景点")
        content = r.content[:300]
        context_parts.append(f"[{i}] {name}: {content}")

    context = "\n\n".join(context_parts) if context_parts else "未找到相关文档。"

    # Initialize Qwen model with streaming
    llm = ChatTongyi(
        model="qwen-plus",
        dashscope_api_key=api_key,
        temperature=0.3,
        max_tokens=2000,
        streaming=True,
    )

    # Create prompt
    system_prompt = """你是一个专业的日本旅游助手，专门回答关于日本旅游景点的问题。
请根据提供的上下文信息，用中文简洁、准确地回答用户的问题。
如果上下文中没有相关信息，请诚实地告诉用户。
回答时要条理清晰，适当使用 Markdown 格式增强可读性。"""

    prompt_template = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "问题：{query}\n\n参考信息：\n{context}\n\n请根据以上参考信息回答问题："),
        ]
    )

    # Create streaming chain
    chain = prompt_template | llm | StrOutputParser()

    # Stream tokens (normalized to append-only chunks).
    # Some adapters can emit non-monotonic/cumulative text fragments.
    # To keep frontend stable, only emit forward deltas.
    token_index = 0
    emitted_text = ""
    async for token in chain.astream({"query": query, "context": context}):
        if not token:
            continue

        # Cumulative fragment: emit only the newly appended suffix.
        if token.startswith(emitted_text):
            delta = token[len(emitted_text) :]
            if delta:
                emitted_text = token
                yield {"type": "token", "content": delta, "index": token_index}
                token_index += 1
            continue

        # Delta fragment: append directly.
        emitted_text += token
        yield {"type": "token", "content": token, "index": token_index}
        token_index += 1


def _generate_llm_response(query: str, results: list[SearchResult]) -> str:
    """
    Generate a response using Qwen LLM via LangChain based on query and retrieved context.

    Args:
        query: User's query
        results: List of retrieved search results

    Returns:
        Generated response from LLM
    """
    try:
        logger.info(f"Generating LLM response for query: {query}")

        # Get API key from environment
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            logger.warning("DASHSCOPE_API_KEY not found, falling back to mock response")
            return _generate_mock_response(query, results)

        logger.info("DASHSCOPE_API_KEY found, initializing Qwen model")

        # Build context from search results
        context_parts = []
        for i, r in enumerate(results[:5], 1):
            name = r.metadata.get("name", "未知景点")
            content = r.content[:300]
            context_parts.append(f"[{i}] {name}: {content}")

        context = "\n\n".join(context_parts) if context_parts else "未找到相关文档。"

        logger.info(f"Context built with {len(context_parts)} parts")

        # Initialize Qwen model via LangChain
        llm = ChatTongyi(
            model="qwen-plus",
            dashscope_api_key=api_key,
            temperature=0.3,
            max_tokens=2000,
        )

        logger.info("Qwen model initialized, creating prompt chain")

        # Create prompt template
        system_prompt = """你是一个专业的日本旅游助手，专门回答关于日本旅游景点的问题。
请根据提供的上下文信息，用中文简洁、准确地回答用户的问题。
如果上下文中没有相关信息，请诚实地告诉用户。
回答时要条理清晰，适当使用 Markdown 格式增强可读性。"""

        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                ("human", "问题：{query}\n\n参考信息：\n{context}\n\n请根据以上参考信息回答问题："),
            ]
        )

        # Create chain
        chain = prompt_template | llm | StrOutputParser()

        logger.info("Invoking LLM chain...")

        # Invoke the chain
        response = chain.invoke({"query": query, "context": context})

        logger.info(
            f"Successfully generated response using Qwen LLM via LangChain (length: {len(response)})"
        )
        return response

    except Exception as e:
        logger.error(f"Error calling Qwen LLM via LangChain: {e}", exc_info=True)
        logger.warning("Falling back to mock response")
        return _generate_mock_response(query, results)


def _generate_mock_response(query: str, results: list[SearchResult]) -> str:
    """
    Generate a mock response based on query and results.

    In production, this would call an LLM with the retrieved context.
    """
    if not results:
        return f"抱歉，我没有找到关于「{query}」的相关信息。请尝试其他问题。"

    # Build context from results
    context_parts = []
    for r in results[:3]:
        context_parts.append(f"- {r.content[:200]}...")

    # Generate response based on query type
    if "賞樱" in query or "樱花" in query:
        response = f"根据您的查询「{query}」，我为您推荐以下东京賞樱地点：\n\n"
        for i, r in enumerate(results[:3], 1):
            name = r.metadata.get("name", "未知景点")
            response += f"**{i}. {name}**\n"
            response += f"{r.content[:150]}...\n\n"
        response += "这些地点都是东京著名的賞樱胜地，建议您在3月下旬至4月上旬前往。"
    elif "历史" in query:
        response = f"关于「{query}」的历史背景：\n\n"
        for r in results[:2]:
            name = r.metadata.get("name", "")
            response += f"**{name}**\n{r.content[:200]}...\n\n"
    else:
        response = f"根据检索结果，关于「{query}」的信息如下：\n\n"
        for i, r in enumerate(results[:3], 1):
            name = r.metadata.get("name", "景点")
            response += f"{i}. **{name}**\n{r.content[:150]}...\n\n"

    return response


async def _calculate_evaluation(
    results: list[SearchResult],
    retrieval_time: float,
    query: str = "",
    response: str = "",
) -> RAGEvaluation:
    """Calculate RAG evaluation metrics."""
    from src.japan_tourist.services.shared import get_ragas_evaluator

    avg_score = sum(r.score for r in results) / len(results) if results else 0

    # Base metrics from result data
    relevance_score = min(0.95, avg_score)
    unique_spots = len(set(r.metadata.get("spot_id", r.id) for r in results)) if results else 0
    diversity_score = round(unique_spots / len(results), 3) if results else 0.0

    defaultdict_metrics = {
        "relevance_score": relevance_score,
        "diversity_score": diversity_score,
        "precision": 0.0,
        "recall": 0.0,
        "f1_score": 0.0,
    }

    precision = 0.0
    recall_val = 0.0
    f1 = 0.0
    faithfulness = None
    answer_relevancy = None

    if results:
        contexts = [r.content[:300] for r in results]

        try:
            evaluator = get_ragas_evaluator()
            evaluator.initialize()
            ragas_scores = await evaluator.evaluate_retrieval(query, contexts, response=response)
            precision = ragas_scores.get("context_precision", 0.0)
            recall_val = ragas_scores.get("context_recall", 0.0)
            f1 = (
                round(2 * precision * recall_val / (precision + recall_val), 3)
                if precision + recall_val > 0
                else 0.0
            )
            faithfulness = ragas_scores.get("faithfulness")
            answer_relevancy = ragas_scores.get("answer_relevancy")
        except Exception as e:
            logger.warning(f"RAGAS evaluation failed in chat endpoint: {e}")

    return RAGEvaluation(
        retrieval_time_ms=retrieval_time,
        total_results=len(results),
        relevance_score=round(relevance_score, 3),
        diversity_score=diversity_score,
        precision=round(precision, 3),
        recall=round(recall_val, 3),
        f1_score=round(f1, 3),
        faithfulness=round(faithfulness, 3) if faithfulness is not None else None,
        answer_relevancy=round(answer_relevancy, 3) if answer_relevancy is not None else None,
    )
