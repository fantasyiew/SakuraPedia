import logging
from typing import Any

from src.japan_tourist.models.document import SearchResult

logger = logging.getLogger(__name__)


def _normalize_bm25(score: float, k: float = 1.0) -> float:
    """Normalize unbounded BM25 score to [0, 1] via x/(x+k)."""
    return score / (score + k) if score > 0 else 0.0


class ElasticsearchService:
    def __init__(
        self,
        host: str = "http://localhost:9200",
        index_name: str = "japan_attractions",
    ):
        self.host = host
        self.index_name = index_name
        self._client: Any = None
        self._initialized = False

    @property
    def client(self) -> Any:
        if self._client is None:
            from elasticsearch import Elasticsearch

            self._client = Elasticsearch(self.host)
            logger.info(f"Elasticsearch client created (host={self.host})")
        return self._client

    def initialize(self) -> None:
        if self._initialized:
            return
        try:
            if not self.client.ping():
                logger.warning("Elasticsearch is not reachable, keyword/hybrid will fall back")
                self._initialized = False
                return
            self._ensure_index()
            self._initialized = True
            logger.info(f"ElasticsearchService initialized (index={self.index_name})")
        except Exception as e:
            logger.warning(f"Elasticsearch init failed: {e}, keyword/hybrid will fall back")
            self._initialized = False

    def _ensure_index(self) -> None:
        if self.client.indices.exists(index=self.index_name):
            return
        mapping = {
            "settings": {
                "analysis": {
                    "analyzer": {
                        "cjk_analyzer": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": ["cjk_width", "lowercase"],
                        }
                    }
                },
                "index": {
                    "number_of_shards": 1,
                    "number_of_replicas": 0,
                },
            },
            "mappings": {
                "properties": {
                    "content": {
                        "type": "text",
                        "analyzer": "cjk_analyzer",
                    },
                    "metadata": {
                        "properties": {
                            "spot_id": {"type": "keyword"},
                            "name": {"type": "text", "analyzer": "cjk_analyzer"},
                            "address": {"type": "text", "analyzer": "cjk_analyzer"},
                            "keywords": {"type": "keyword"},
                            "seasons": {"type": "keyword"},
                            "content_type": {"type": "keyword"},
                            "chunk_index": {"type": "integer"},
                            "total_chunks": {"type": "integer"},
                        }
                    },
                }
            },
        }
        self.client.indices.create(index=self.index_name, body=mapping)
        logger.info(f"Created Elasticsearch index: {self.index_name}")

    async def index_documents(self, documents: list[dict[str, Any]]) -> int:
        if not self._initialized:
            self.initialize()
        if not self._initialized:
            logger.warning("ES not available, skipping document indexing")
            return 0

        from elasticsearch.helpers import streaming_bulk

        actions = []
        for doc in documents:
            metadata = doc.get("metadata", {})
            spot_id = metadata.get("spot_id", "")
            if not spot_id:
                continue
            actions.append(
                {
                    "_index": self.index_name,
                    "_id": spot_id,
                    "_source": {
                        "content": doc.get("content", ""),
                        "metadata": metadata,
                    },
                }
            )

        if not actions:
            return 0

        success = 0
        try:
            for ok, _ in streaming_bulk(self.client, actions, chunk_size=100):
                if ok:
                    success += 1
        except Exception as e:
            logger.error(f"ES bulk indexing failed: {e}")
            return 0

        logger.info(f"Indexed {success} documents to ES index {self.index_name}")
        return success

    async def index_document(self, document: dict[str, Any]) -> bool:
        if not self._initialized:
            self.initialize()
        if not self._initialized:
            return False

        metadata = document.get("metadata", {})
        spot_id = metadata.get("spot_id", "")
        if not spot_id:
            return False

        try:
            self.client.index(
                index=self.index_name,
                id=spot_id,
                body={
                    "content": document.get("content", ""),
                    "metadata": metadata,
                },
            )
            return True
        except Exception as e:
            logger.warning(f"ES index document failed: {e}")
            return False

    async def delete_index(self) -> None:
        try:
            if self.client.indices.exists(index=self.index_name):
                self.client.indices.delete(index=self.index_name)
                logger.info(f"Deleted ES index: {self.index_name}")
        except Exception as e:
            logger.warning(f"Failed to delete ES index: {e}")
        self._initialized = False

    async def search_keyword(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[SearchResult]:
        if not self._initialized:
            self.initialize()
        if not self._initialized:
            raise ConnectionError("Elasticsearch is not available")

        body = {
            "size": top_k,
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": [
                        "content^2",
                        "metadata.name^3",
                        "metadata.keywords^2",
                    ],
                    "type": "best_fields",
                    "operator": "or",
                }
            },
        }

        try:
            resp = self.client.search(index=self.index_name, body=body)
        except Exception as e:
            logger.error(f"ES search failed: {e}")
            raise

        results = []
        for hit in resp["hits"]["hits"]:
            source = hit["_source"]
            raw_score = hit["_score"]
            normalized = _normalize_bm25(raw_score)

            meta = source.get("metadata", {})
            results.append(
                SearchResult(
                    id=meta.get("spot_id", hit["_id"]),
                    content=source.get("content", ""),
                    score=round(normalized, 4),
                    metadata=meta,
                )
            )

        return results

    async def search_keyword_scored(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[tuple[SearchResult, float]]:
        raw = await self.search_keyword(query, top_k)
        return [(r, r.score) for r in raw]
