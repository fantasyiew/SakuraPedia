"""Configuration management using pydantic-settings."""

from enum import Enum
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class FusionMethod(str, Enum):
    """Available fusion methods for hybrid search (vector + keyword)."""

    RRF = "rrf"
    LINEAR_WEIGHTED = "linear_weighted"


class QueryParserConfig(BaseSettings):
    """Query parser configuration."""

    model_config = SettingsConfigDict(env_prefix="QUERY_PARSER_")

    language_detection: Literal["auto", "manual"] = "auto"
    default_language: str = "en"
    supported_languages: list[str] = Field(default=["zh", "en", "ja"])


class RetrieverConfig(BaseSettings):
    """Retriever configuration."""

    model_config = SettingsConfigDict(env_prefix="RETRIEVER_")

    vector_db_url: str = "http://localhost:6333"
    collection_name: str = "japan_attractions"
    embedding_model: str = "text-embedding-v3"
    embedding_dimension: int = 1024
    top_k: int = 10
    similarity_threshold: float = 0.7
    hybrid_weights_semantic: float = Field(default=0.7, alias="SEMANTIC_WEIGHT")
    hybrid_weights_keyword: float = Field(default=0.3, alias="KEYWORD_WEIGHT")
    fusion_method: FusionMethod = Field(
        default=FusionMethod.RRF,
        alias="FUSION_METHOD",
        description="Method to fuse vector and keyword results: 'rrf' (default) or 'linear_weighted'",
    )
    rrf_k: int = Field(
        default=60,
        alias="RRF_K",
        description="RRF smoothing constant k. Higher values dampen rank differences. Default 60.",
        ge=0,
    )
    hybrid_candidate_multiplier: int = Field(
        default=2,
        alias="HYBRID_CANDIDATE_MULTIPLIER",
        description="Multiplier for hybrid search candidate pool. Each side fetches top_k × this many docs.",
        ge=1,
    )
    es_host: str = Field(default="http://localhost:9200")
    es_index_name: str = Field(default="japan_attractions")


class GeneratorConfig(BaseSettings):
    """Generator configuration."""

    model_config = SettingsConfigDict(env_prefix="GENERATOR_")

    llm_model: str = "gpt-4"
    max_tokens: int = 2000
    temperature: float = 0.3
    citation_format: str = "[{id}]"


class AgentConfig(BaseSettings):
    """LangGraph agent configuration."""

    model_config = SettingsConfigDict(env_prefix="AGENT_")

    max_retrieval_iterations: int = 3
    max_regeneration_attempts: int = 2
    session_timeout_minutes: int = 30


class RerankerConfig(BaseSettings):
    """Reranker configuration."""

    model_config = SettingsConfigDict(env_prefix="RERANKER_")

    model_name: str = "BAAI/bge-reranker-v2-m3"
    dashscope_model: str = "gte-rerank-v2"
    candidate_multiplier: int = 2
    max_candidate_length: int = 300
    enabled: bool = True


class EvaluationConfig(BaseSettings):
    """Evaluation configuration."""

    model_config = SettingsConfigDict(env_prefix="EVALUATION_")

    enabled: bool = True
    schedule: str = "0 2 * * *"
    ragas_metrics: list[str] = Field(
        default=["context_precision", "faithfulness", "answer_relevancy"],
        description="Active RAGAS metrics (future: context_recall, faithfulness, answer_relevancy)",
    )
    ragas_llm: str = Field(
        default="qwen-plus",
        description="LLM model for RAGAS evaluator",
    )
    metrics: list[str] = Field(
        default=["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
    )
    target_faithfulness: float = 0.95
    target_answer_relevancy: float = 0.85
    target_context_precision: float = 0.80
    target_context_recall: float = 0.75


class LoggingConfig(BaseSettings):
    """Logging configuration."""

    model_config = SettingsConfigDict(env_prefix="LOG_")

    level: str = "INFO"
    format: Literal["json", "text"] = "json"
    correlation_id_enabled: bool = True


class PipelineConfig(BaseSettings):
    """Main pipeline configuration combining all components."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="PIPELINE_",
        extra="ignore",
    )

    query_parser: QueryParserConfig = Field(default_factory=QueryParserConfig)
    retriever: RetrieverConfig = Field(default_factory=RetrieverConfig)
    generator: GeneratorConfig = Field(default_factory=GeneratorConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    reranker: RerankerConfig = Field(default_factory=RerankerConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


# Global configuration instance
_config: PipelineConfig | None = None


def get_config() -> PipelineConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = PipelineConfig()
    return _config


def reload_config() -> PipelineConfig:
    """Reload configuration from environment."""
    global _config
    _config = PipelineConfig()
    return _config
