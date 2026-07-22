import logging
import os
from typing import Any

from langchain_community.chat_models import ChatTongyi
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from src.japan_tourist.models.metadata_filter import KEYWORDS_VALUES, MetadataFilter

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_TEMPLATE = """你是一个旅游景点查询元数据提取助手。根据用户的中文查询，提取 JSON 格式的过滤条件。

你输出的 JSON 必须严格遵循以下 JSON Schema，不要包含多余文字：

{schema}

字段说明：
- name: 景点名称（精确匹配，如"浅草寺""东京塔"）。只提取明确提到的景点名称。
- address: 地址关键词（精确匹配，如"台东区""墨田区""港区"）
- keywords: 景点关键词列表。从数据集中的标准关键词中选取，可选值：{keywords_str}
- seasons: 适宜季节。季节推理规则：
  · 3-5月 → "春季"
  · 6-8月 → "夏季"
  · 9-11月 → "秋季"
  · 12-2月 → "冬季"
  · 用户说"全年"或没有提到季节 → "全年适宜"
  · "赏樱""花见" → "春季"
  · "红叶""枫叶" → "秋季"
  · "避暑" → "夏季"
- nearby: 附近景点列表（如["上野公园", "新宿"]），例如东京塔附近→"东京塔"

规则：
1. 只提取用户查询中明确表达的信息，不要臆测
2. 如果查询未提及任何可过滤维度，返回空对象 {{}}
3. 返回严格 JSON，不要多余文字"""


def _build_system_prompt() -> str:
    keywords_str = ", ".join(sorted(set(KEYWORDS_VALUES)))
    schema = MetadataFilter.json_schema_str()
    return SYSTEM_PROMPT_TEMPLATE.format(schema=schema, keywords_str=keywords_str)


class MetadataFilterService:
    def __init__(self, model: str = "qwen-plus"):
        self._model = model
        self._llm: ChatTongyi | None = None
        self._structured_llm: Any | None = None
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if api_key:
            self._llm = ChatTongyi(
                model=self._model,
                dashscope_api_key=api_key,
                temperature=0.05,
                max_tokens=500,
            )
            try:
                # with_structured_output returns a BaseChatModel subclass
                # that invokes tool calling and returns Pydantic model directly
                self._structured_llm = self._llm.with_structured_output(
                    MetadataFilter,
                    method="function_calling",
                )
                logger.info("MetadataFilterService: using structured output (function calling)")
            except Exception as e:
                logger.warning(
                    f"MetadataFilterService: structured output not available, "
                    f"falling back to manual JSON parsing: {e}"
                )
                self._structured_llm = None
            self._initialized = True
            logger.info(f"MetadataFilterService initialized (model={self._model})")
        else:
            logger.warning("DASHSCOPE_API_KEY not set, metadata filter extraction disabled")
            self._initialized = True

    async def extract(self, query: str) -> MetadataFilter:
        if not self._initialized:
            self.initialize()
        if not self._llm:
            return MetadataFilter()

        # Try structured output (function calling) first
        if self._structured_llm is not None:
            try:
                result = await self._structured_llm.ainvoke([HumanMessage(content=query)])
                if isinstance(result, MetadataFilter):
                    logger.info(
                        f"Structured extraction: {result.model_dump(exclude_none=True)} "
                        f"from query: {query}"
                    )
                    return result
            except Exception as e:
                logger.warning(f"Structured extraction failed, falling back: {e}")

        # Fallback: manual prompt + model_validate_json
        try:
            messages = [
                SystemMessage(content=_build_system_prompt()),
                HumanMessage(content=f"Q: {query}\nA:"),
            ]
            response = await self._llm.ainvoke(messages)
            content = response.content
            raw = content.strip() if isinstance(content, str) else str(content).strip()

            # Strip markdown code fences if present
            if raw.startswith("```"):
                parts = raw.split("\n", 1)
                raw = parts[-1] if len(parts) > 1 else raw
                parts = raw.rsplit("\n", 1)
                raw = parts[0] if len(parts) > 1 else raw
                if raw.endswith("```"):
                    raw = raw[:-3]
            raw_text = raw.strip()

            result = MetadataFilter.model_validate_json(raw_text)
            logger.info(
                f"Manual extraction: {result.model_dump(exclude_none=True)} from query: {query}"
            )
            return result
        except ValidationError as e:
            logger.warning(f"Pydantic validation failed: {e}, returning empty filter")
            return MetadataFilter()
        except Exception as e:
            logger.warning(f"Metadata filter extraction failed: {e}, returning empty filter")
            return MetadataFilter()
