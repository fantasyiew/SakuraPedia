# Design Document: Japan Tourist Attractions Encyclopedia

## Overview

The Japan Tourist Attractions Encyclopedia is an AI-powered interactive system that provides detailed information about Japanese tourist attractions through natural language queries. The system implements an Agentic RAG architecture using LangGraph for workflow orchestration, combining intelligent retrieval with faithful response generation.

### Key Design Goals

1. **Multi-language Support**: Handle queries in Chinese, English, and Japanese seamlessly
2. **Faithful Responses**: Generate responses strictly grounded in retrieved documents, never fabricating information
3. **Intelligent Retrieval**: Use agentic decision-making to determine when and how to search
4. **Transparent Limitations**: Explicitly state when information is unavailable rather than guessing

### Technology Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| Workflow Orchestration | LangGraph | Agent-based control flow with state management |
| LLM | OpenAI GPT-4 / Qwen | Multi-language support, structured output |
| Embedding Model | text-embedding-3-small / BAAI/bge-m3 | Multi-language embeddings |
| Vector Database | Qdrant | High performance, hybrid search, self-hostable |
| Evaluation Framework | RAGAS | Purpose-built RAG metrics |
| Backend Framework | FastAPI | Async support, OpenAPI documentation |

---

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph Client Layer
        UI[Web/Mobile UI]
        API[REST API]
    end

    subgraph Application Layer
        LG[LangGraph Agent]
        QP[Query Parser]
        SQG[Search Query Generator]
        RF[Response Formatter]
    end

    subgraph RAG Pipeline
        RET[Retriever]
        RG[Relevance Grader]
        GEN[Generator]
        HG[Hallucination Detector]
    end

    subgraph Data Layer
        VDB[(Qdrant Vector DB)]
        CACHE[(Response Cache)]
        META[(Metadata Store)]
    end

    subgraph Evaluation Layer
        EVL[RAGAS Evaluator]
        LOGS[(Metrics Logs)]
    end

    UI --> API
    API --> LG
    LG --> QP
    QP --> SQG
    SQG --> RET
    RET --> VDB
    VDB --> RET
    RET --> RG
    RG -->|Relevant| GEN
    RG -->|Not Relevant| SQG
    GEN --> HG
    HG --> RF
    RF --> API
    LG --> CACHE
    EVL --> LOGS
    EVL --> GEN
    EVL --> RET
```

### LangGraph Workflow State Machine

```mermaid
stateDiagram-v2
    [*] --> QueryAnalysis
    QueryAnalysis --> NeedsRetrieval: Retrieval Needed
    QueryAnalysis --> DirectResponse: No Retrieval Needed
    
    NeedsRetrieval --> QueryFormulation
    QueryFormulation --> Retrieval
    Retrieval --> RelevanceGrading
    
    RelevanceGrading --> SufficientResults: Relevant
    RelevanceGrading --> QueryRefinement: Not Relevant
    QueryRefinement --> Retrieval: iterations < 3
    QueryRefinement --> InsufficientInfo: iterations >= 3
    
    SufficientResults --> ResponseGeneration
    ResponseGeneration --> FaithfulnessCheck
    
    FaithfulnessCheck --> ResponseFormatting: Faithful
    FaithfulnessCheck --> ResponseRegeneration: Not Faithful
    ResponseRegeneration --> ResponseGeneration: attempts < 2
    ResponseRegeneration --> InsufficientInfo: attempts >= 2
    
    DirectResponse --> ResponseFormatting
    InsufficientInfo --> ResponseFormatting
    ResponseFormatting --> [*]
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant LG as LangGraph Agent
    participant QP as Query Parser
    participant RET as Retriever
    participant VDB as Qdrant
    participant GEN as Generator
    participant RF as Response Formatter

    U->>API: POST /query {query, session_id}
    API->>LG: invoke(query, session_id)
    LG->>QP: parse(query)
    QP-->>LG: ParsedQuery{intent, entities, language}
    
    alt Retrieval Needed
        LG->>RET: retrieve(search_query, top_k)
        RET->>VDB: hybrid_search(vector, keywords)
        VDB-->>RET: Documents[]
        RET-->>LG: RetrievalResult[]
        
        alt Results Relevant
            LG->>GEN: generate(query, context)
            GEN-->>LG: GeneratedResponse
        else Results Insufficient
            LG->>RET: retrieve(refined_query)
            Note over LG,RET: Up to 3 iterations
        end
    end
    
    LG->>RF: format(response, citations)
    RF-->>LG: FormattedResponse
    LG-->>API: AgentState{response, sources}
    API-->>U: Response{answer, sources, metadata}
```

---

## Components and Interfaces

### 1. Query Parser

**Purpose**: Parse natural language queries into structured representations.

**Interface**:
```python
class ParsedQuery:
    raw_query: str
    language: Literal["zh", "en", "ja"]
    intent: QueryIntent
    entities: list[Entity]
    constraints: dict[str, Any]
    confidence: float

class Entity:
    type: Literal["location", "attraction", "attraction_type", "temporal"]
    value: str
    normalized_value: str

class QueryIntent(Enum):
    SPECIFIC_ATTRACTION = "specific_attraction"
    REGIONAL_EXPLORATION = "regional_exploration"
    COMPARISON = "comparison"
    RECOMMENDATION = "recommendation"
    PRACTICAL_INFO = "practical_info"
    UNKNOWN = "unknown"

class QueryParser:
    def parse(self, query: str, context: ConversationContext | None) -> ParsedQuery:
        """Parse query with optional conversation context."""
        ...
```

**Design Decisions**:
- Language detection using langdetect with fallback to LLM-based detection
- Entity extraction using NER model fine-tuned for tourism domain
- Intent classification using few-shot prompting with examples per language

### 2. Search Query Generator

**Purpose**: Transform parsed queries into optimized vector database queries.

**Interface**:
```python
class SearchQuery:
    vector_query: str
    keyword_filters: dict[str, list[str]]
    hybrid_weights: tuple[float, float]  # (semantic, keyword)
    top_k: int
    similarity_threshold: float

class SearchQueryGenerator:
    def generate(self, parsed_query: ParsedQuery) -> SearchQuery:
        """Generate optimized search query from parsed query."""
        ...
    
    def expand_with_synonyms(self, query: str, language: str) -> list[str]:
        """Expand query with language-specific synonyms."""
        ...
```

**Design Decisions**:
- Query expansion using tourism-specific synonym dictionaries per language
- Hybrid search weights configurable per intent type
- Dynamic top_k based on query complexity

### 3. Retriever

**Purpose**: Execute hybrid search against the vector database.

**Interface**:
```python
class RetrievalResult:
    documents: list[AttractionDocument]
    scores: list[float]
    query_time_ms: float
    total_count: int

class Retriever:
    def __init__(self, vector_db: VectorDatabase, config: RetrieverConfig):
        ...
    
    async def retrieve(self, search_query: SearchQuery) -> RetrievalResult:
        """Execute hybrid search combining semantic and keyword matching."""
        ...
    
    async def batch_retrieve(
        self, 
        queries: list[SearchQuery]
    ) -> list[RetrievalResult]:
        """Batch retrieval for multiple queries."""
        ...
```

**Design Decisions**:
- Hybrid search: weighted combination of vector similarity and BM25
- Pre-filtering by language and region when applicable
- Result deduplication based on document ID

### 4. Relevance Grader

**Purpose**: Evaluate whether retrieved documents are relevant to the query.

**Interface**:
```python
class RelevanceGrade:
    is_relevant: bool
    relevance_scores: list[float]
    reasoning: str
    suggested_refinements: list[str]

class RelevanceGrader:
    def grade(
        self, 
        query: ParsedQuery, 
        documents: list[AttractionDocument]
    ) -> RelevanceGrade:
        """Grade document relevance using LLM."""
        ...
```

**Design Decisions**:
- LLM-based grading with structured output
- Threshold configurable per intent type
- Provides refinement suggestions for iterative retrieval

### 5. Generator

**Purpose**: Generate faithful responses grounded in retrieved documents.

**Interface**:
```python
class GeneratedResponse:
    content: str
    claims: list[Claim]
    source_ids: list[str]
    unavailable_info: list[str]  # Requested info not in sources

class Claim:
    statement: str
    source_id: str
    source_excerpt: str

class Generator:
    def __init__(self, llm: LLM, config: GeneratorConfig):
        ...
    
    async def generate(
        self, 
        query: ParsedQuery,
        documents: list[AttractionDocument]
    ) -> GeneratedResponse:
        """Generate response with explicit claim tracking."""
        ...
```

**Design Decisions**:
- Structured generation with claim extraction
- Explicit tracking of unavailable information
- Language-matched response generation
- Citation format: `[1]`, `[2]` with source linking

### 6. Hallucination Detector

**Purpose**: Verify that generated responses are faithful to source documents.

**Interface**:
```python
class FaithfulnessResult:
    is_faithful: bool
    ungrounded_claims: list[str]
    confidence: float

class HallucinationDetector:
    def check(
        self, 
        response: GeneratedResponse,
        documents: list[AttractionDocument]
    ) -> FaithfulnessResult:
        """Check if all claims are grounded in source documents."""
        ...
```

**Design Decisions**:
- Claim-by-claim verification against source text
- Uses NLI (Natural Language Inference) model for entailment checking
- Configurable strictness threshold

### 7. Response Formatter

**Purpose**: Format responses with proper structure and citations.

**Interface**:
```python
class FormattedResponse:
    markdown: str
    sections: list[ResponseSection]
    citations: list[Citation]
    metadata: ResponseMetadata

class ResponseSection:
    title: str
    content: str
    level: int

class Citation:
    id: str
    document_name: str
    source_url: str | None

class ResponseFormatter:
    def format(
        self, 
        response: GeneratedResponse,
        documents: list[AttractionDocument],
        format_type: Literal["detailed", "summary"]
    ) -> FormattedResponse:
        """Format response as valid markdown with citations."""
        ...
```

**Design Decisions**:
- Markdown output with consistent section structure
- Automatic citation insertion at claim points
- Format type determined by query intent

### 8. LangGraph Agent

**Purpose**: Orchestrate the agentic RAG workflow with state management.

**Interface**:
```python
class AgentState(TypedDict):
    query: str
    session_id: str
    parsed_query: ParsedQuery | None
    search_queries: list[SearchQuery]
    retrieval_results: list[RetrievalResult]
    generated_response: GeneratedResponse | None
    formatted_response: FormattedResponse | None
    iteration_count: int
    needs_clarification: bool
    clarification_question: str | None
    unavailable_info: list[str]
    metadata: dict[str, Any]

class LangGraphAgent:
    def __init__(self, config: AgentConfig):
        self.graph = self._build_graph()
    
    async def invoke(self, query: str, session_id: str) -> AgentState:
        """Execute the agent workflow."""
        ...
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state machine."""
        ...
```

**Design Decisions**:
- StateGraph with typed state for type safety
- Conditional edges based on relevance and faithfulness checks
- Maximum 3 retrieval iterations, 2 regeneration attempts
- Session state persistence for multi-turn conversations

---

## Data Models

### Attraction Document

```python
class AttractionDocument(BaseModel):
    """Core document model for tourist attractions."""
    
    id: str = Field(description="Unique document identifier")
    name: MultiLanguageText = Field(description="Attraction name in all supported languages")
    location: Location = Field(description="Geographic location")
    description: MultiLanguageText = Field(description="Detailed description")
    attraction_type: list[str] = Field(description="Types: temple, shrine, museum, park, etc.")
    
    # Optional practical information
    opening_hours: OpeningHours | None = Field(default=None)
    admission_fee: AdmissionFee | None = Field(default=None)
    access: AccessInfo | None = Field(default=None)
    
    # Rich content
    highlights: list[MultiLanguageText] = Field(default_factory=list)
    seasonal_info: list[SeasonalInfo] = Field(default_factory=list)
    tips: list[MultiLanguageText] = Field(default_factory=list)
    cultural_context: MultiLanguageText | None = Field(default=None)
    accessibility: AccessibilityInfo | None = Field(default=None)
    
    # Metadata
    source: str = Field(description="Data source identifier")
    last_updated: datetime = Field(description="Last update timestamp")
    language: str = Field(description="Primary language of the document")
    embedding: list[float] | None = Field(default=None, exclude=True)
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "kinkaku-ji-kyoto",
                "name": {
                    "en": "Kinkaku-ji",
                    "zh": "金阁寺",
                    "ja": "金閣寺"
                },
                "location": {
                    "prefecture": "Kyoto",
                    "city": "Kyoto",
                    "address": "1 Kinkakujicho, Kita Ward",
                    "coordinates": {"lat": 35.0394, "lng": 135.7292}
                },
                "description": {
                    "en": "A Zen Buddhist temple officially known as Rokuon-ji...",
                    "zh": "正式名称为鹿苑寺的禅宗佛教寺庙...",
                    "ja": "正式名称は鹿苑寺という禅宗仏教寺院..."
                },
                "attraction_type": ["temple", "unesco_heritage"],
                "opening_hours": {
                    "open": "09:00",
                    "close": "17:00",
                    "notes": {"en": "Open year-round"}
                },
                "admission_fee": {
                    "adult": 500,
                    "currency": "JPY",
                    "notes": None
                }
            }
        }


class MultiLanguageText(BaseModel):
    """Text in multiple languages."""
    en: str | None = None
    zh: str | None = None
    ja: str | None = None
    
    def get(self, language: str) -> str:
        """Get text in specified language, fallback to available."""
        ...


class Location(BaseModel):
    prefecture: str
    city: str
    address: str | None = None
    coordinates: Coordinates | None = None


class Coordinates(BaseModel):
    lat: float
    lng: float


class OpeningHours(BaseModel):
    open: str
    close: str
    notes: MultiLanguageText | None = None
    seasonal_variations: list[SeasonalHours] | None = None


class AdmissionFee(BaseModel):
    adult: float | None = None
    child: float | None = None
    senior: float | None = None
    currency: str = "JPY"
    notes: MultiLanguageText | None = None


class AccessInfo(BaseModel):
    nearest_station: str | None = None
    walking_time: int | None = None  # minutes
    bus_route: str | None = None
    parking: MultiLanguageText | None = None


class SeasonalInfo(BaseModel):
    season: Literal["spring", "summer", "autumn", "winter"]
    highlights: MultiLanguageText
    best_time: str | None = None


class AccessibilityInfo(BaseModel):
    wheelchair_accessible: bool | None = None
    facilities: list[str] = Field(default_factory=list)
    notes: MultiLanguageText | None = None
```

### Vector Database Schema

```python
class VectorDocument(BaseModel):
    """Schema for Qdrant vector storage."""
    
    id: str  # Same as AttractionDocument.id
    vector: list[float]  # Embedding vector
    payload: dict  # Flattened AttractionDocument for filtering
```

**Qdrant Collection Configuration**:
```python
collection_config = {
    "vectors": {
        "size": 1024,  # bge-m3 embedding dimension
        "distance": "Cosine"
    },
    "payload_schema": {
        "prefecture": "keyword",
        "city": "keyword",
        "attraction_type": "keyword",
        "language": "keyword",
        "last_updated": "datetime"
    }
}
```

### Session and Conversation Models

```python
class ConversationSession(BaseModel):
    id: str
    created_at: datetime
    last_activity: datetime
    message_count: int
    language_preference: str | None = None


class ConversationMessage(BaseModel):
    id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    timestamp: datetime
    sources: list[str] | None = None
    metadata: dict[str, Any] | None = None


class ConversationContext(BaseModel):
    """Context for multi-turn conversations."""
    session_id: str
    recent_messages: list[ConversationMessage]
    mentioned_attractions: list[str]
    mentioned_locations: list[str]
    user_language: str
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Query Parsing Completeness

*For any* valid User Query, the Query_Parser SHALL produce a structured representation containing intent classification, extracted entities (location names, attraction types, temporal references), and constraints.

**Validates: Requirements 9.1, 9.2, 9.4**

### Property 2: Query Parsing Round-Trip

*For any* valid User Query, parsing to structured representation and formatting back to query string SHALL produce a semantically equivalent Query.

**Validates: Requirements 9.4**

### Property 3: Retrieval Correctness

*For any* Query q and configured top-k value, the Vector_Database SHALL return exactly k documents (or fewer if insufficient matches), all with semantic similarity scores above the configured threshold.

**Validates: Requirements 2.1, 2.3**

### Property 4: Retrieval Consistency

*For any* Query q, executing retrieval twice with the same parameters SHALL return the same Retrieval_Results in the same order.

**Validates: Requirements 2.1**

### Property 5: Hybrid Search Weight Normalization

*For any* hybrid search configuration, the semantic weight and keyword weight SHALL sum to 1.0 within floating-point tolerance.

**Validates: Requirements 2.4**

### Property 6: Agent State Consistency

*For any* LangGraph_Agent state transition, the resulting state SHALL be reachable from the previous state through a valid transition defined in the agent graph, AND conversation context SHALL be preserved across multi-turn interactions.

**Validates: Requirements 1.4, 3.1, 3.4**

### Property 7: Iterative Retrieval Bounds

*For any* Query requiring iterative retrieval, the LangGraph_Agent SHALL perform at most 3 retrieval iterations.

**Validates: Requirements 3.3**

### Property 8: Response Faithfulness

*For any* Response r generated from Retrieval_Results D:
- Every factual claim in r SHALL be supported by at least one document in D
- No factual claim in r SHALL contradict any document in D
- No factual claim in r SHALL be fabricated or inferred from incomplete information

**Validates: Requirements 5.1, 5.4, 5.6**

### Property 9: Information Availability Honesty

*For any* Response r where specific information (opening hours, admission fees, access methods) is NOT present in the retrieved Attraction_Documents, the AI_Assistant SHALL explicitly state "information not available" rather than generating, inferring, or guessing such information.

**Validates: Requirements 4.6, 5.7**

### Property 10: Conflict Acknowledgment

*For any* Response r where multiple Attraction_Documents contain conflicting information, the AI_Assistant SHALL acknowledge the discrepancy and present both perspectives.

**Validates: Requirements 5.5**

### Property 11: Citation Presence

*For any* Response r containing factual claims, the Response_Formatter SHALL include citations to source Attraction_Documents in a consistent format.

**Validates: Requirements 5.2, 10.2**

### Property 12: Response Format Validity

*For any* Response r, the Response_Formatter output SHALL be valid markdown that can be parsed without errors, with clear sections and headings, and appropriate list formatting for multiple attractions.

**Validates: Requirements 10.1, 10.3, 10.5**

### Property 13: Embedding Dimension Consistency

*For any* Attraction_Document d, the embedding vector SHALL have dimension equal to the Embedding_Model output dimension.

**Validates: Requirements 2.2, 8.3**

### Property 14: Document Ingestion Deduplication

*For any* Attraction_Document d, ingesting d twice SHALL result in exactly one entry in the Vector_Database.

**Validates: Requirements 8.5**

### Property 15: Metadata Preservation

*For any* Attraction_Document d with metadata (source, last_updated, language), the Vector_Database entry SHALL preserve all metadata fields after ingestion.

**Validates: Requirements 8.4**

### Property 16: Evaluation Metric Bounds

*For any* Evaluation_Metric m, the computed value SHALL be in the range [0, 1] for normalized metrics (precision, recall, F1, faithfulness, relevance) or a non-negative value for count-based metrics.

**Validates: Requirements 6.1, 6.2, 6.3**

### Property 17: Multi-Language Support

*For any* User Query in Chinese, English, or Japanese, the AI_Assistant SHALL successfully parse, process, and generate a response in the same language as the query.

**Validates: Requirements 1.2**

### Property 18: Response Completeness

*For any* Query about a specific attraction, the Response SHALL include the attraction name, location, and description when available in the retrieved documents.

**Validates: Requirements 4.1**

### Property 19: Accessibility Information Inclusion

*For any* Attraction with accessibility information available in the retrieved documents, the Response SHALL include accessibility details.

**Validates: Requirements 4.5**

### Property 20: Search Query Generator Idempotence

*For any* parsed Query q, applying Search_Query_Generator twice SHALL produce equivalent search queries.

**Validates: Requirements 9.3, 9.5**

---

## Error Handling

### Error Categories

| Category | Description | Handling Strategy |
|----------|-------------|-------------------|
| Query Parsing Error | Unable to parse query intent or entities | Request clarification from user |
| Retrieval Error | Vector database connection or query failure | Retry with exponential backoff, fallback to cached results |
| No Relevant Documents | All retrieved documents below relevance threshold | State "information not available", suggest alternatives |
| Generation Error | LLM API failure or timeout | Retry with simplified prompt, fallback to template response |
| Faithfulness Check Failure | Generated response contains ungrounded claims | Regenerate with stricter grounding instructions |
| Language Detection Error | Cannot determine query language | Default to English, ask user to specify |

### Error Response Format

```python
class ErrorResponse(BaseModel):
    error_type: str
    message: str
    user_message: str  # User-friendly message in detected language
    suggested_action: str | None
    retry_possible: bool
```

### Graceful Degradation

1. **Partial Information**: When some requested information is unavailable, provide what is available and explicitly state what is missing
2. **Language Fallback**: If response in user's preferred language is unavailable, provide in available language with notice
3. **Retrieval Degradation**: If hybrid search fails, fall back to pure vector search
4. **Generation Degradation**: If LLM fails, provide structured summary from document metadata

---

## Testing Strategy

### Property-Based Testing

This feature involves complex data transformations (query parsing, embedding generation, response formatting) and retrieval logic that benefit from property-based testing. The following properties will be tested using a PBT framework (hypothesis for Python).

**Test Configuration**:
- Framework: Hypothesis
- Minimum iterations: 100 per property
- Tag format: `Feature: japan-tourist-attractions, Property {number}: {property_text}`

**Property Tests**:

| Property | Test Strategy |
|----------|---------------|
| Query Parsing Completeness | Generate random queries, verify structured output has intent, entities, constraints |
| Query Parsing Round-Trip | Generate random queries, parse, format, verify semantic equivalence |
| Retrieval Correctness | Generate random queries and document sets, verify top-k count and threshold |
| Retrieval Consistency | Generate random queries, execute twice, verify identical results |
| Hybrid Search Weights | Generate random configurations, verify weights sum to 1.0 |
| Agent State Consistency | Generate state transitions, verify reachability in graph and context preservation |
| Iterative Retrieval Bounds | Generate queries with difficult retrieval, verify iteration count <= 3 |
| Response Faithfulness | Generate random documents and responses, verify all claims grounded, no contradictions |
| Information Availability Honesty | Generate documents with missing fields, verify "not available" stated |
| Conflict Acknowledgment | Generate documents with conflicts, verify discrepancy acknowledged |
| Citation Presence | Generate random responses with claims, verify citations present |
| Response Format Validity | Generate random responses, verify markdown parses, has structure |
| Embedding Dimension | Generate random documents, verify embedding dimensions match config |
| Document Deduplication | Generate documents, ingest twice, verify single entry |
| Metadata Preservation | Generate documents with metadata, verify preservation after ingestion |
| Evaluation Metric Bounds | Generate random evaluation results, verify bounds |
| Multi-Language Support | Generate random queries in zh/en/ja, verify processing and response language |
| Response Completeness | Generate attraction queries, verify name, location, description present |
| Accessibility Inclusion | Generate attractions with/without accessibility info, verify correct inclusion |
| Search Query Idempotence | Generate parsed queries, apply generator twice, verify equivalence |

### Unit Tests

Unit tests cover specific examples, edge cases, and integration points:

**Query Parser Tests**:
- Chinese query parsing with location entities
- English query parsing with temporal references
- Japanese query parsing with attraction types
- Ambiguous query detection
- Multi-turn context handling

**Retriever Tests**:
- Hybrid search with various weight configurations
- Pre-filtering by prefecture and city
- Result deduplication
- Empty result handling

**Generator Tests**:
- Response generation with complete information
- Response generation with partial information (explicit "not available")
- Response generation with conflicting information
- Multi-language response generation
- Citation insertion

**Response Formatter Tests**:
- Detailed format for specific attraction queries
- Summary format for regional exploration
- List format for multiple attractions
- Citation formatting

### Integration Tests

Integration tests verify end-to-end workflows:

1. **Full Query Flow**: User query → parsed → retrieved → generated → formatted response
2. **Iterative Retrieval**: Query with insufficient initial results → refined query → better results
3. **Multi-turn Conversation**: Follow-up query with context from previous exchange
4. **Evaluation Pipeline**: Run RAGAS evaluation on test dataset

### Evaluation Framework

Using RAGAS (Retrieval Augmented Generation Assessment) for automated RAG evaluation:

**Metrics**:

| Metric | Description | Target |
|--------|-------------|--------|
| Faithfulness | Claims grounded in context | ≥ 0.95 |
| Answer Relevancy | Response addresses query | ≥ 0.85 |
| Context Precision | Retrieved documents relevant | ≥ 0.80 |
| Context Recall | All needed documents retrieved | ≥ 0.75 |

**Evaluation Pipeline**:
```python
class RAGASEvaluator:
    def __init__(self, llm: LLM):
        self.metrics = [
            Faithfulness(),
            AnswerRelevancy(),
            ContextPrecision(),
            ContextRecall()
        ]
    
    async def evaluate(
        self, 
        test_cases: list[EvaluationCase]
    ) -> EvaluationReport:
        """Run RAGAS evaluation on test cases."""
        ...
    
    async def generate_report(
        self, 
        results: list[EvaluationResult]
    ) -> EvaluationReport:
        """Generate comprehensive evaluation report."""
        ...
```

**Test Dataset**:
- Curated set of 100+ queries across languages
- Ground truth answers for reference-based metrics
- Diverse query types: specific, regional, comparison, practical

---

## API Design

### REST API Endpoints

```yaml
openapi: 3.0.0
info:
  title: Japan Tourist Attractions Encyclopedia API
  version: 1.0.0

paths:
  /api/v1/query:
    post:
      summary: Submit a natural language query
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/QueryRequest'
      responses:
        '200':
          description: Successful response
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/QueryResponse'
        '400':
          description: Invalid request
        '500':
          description: Server error

  /api/v1/sessions:
    post:
      summary: Create a new conversation session
      responses:
        '200':
          description: Session created

  /api/v1/sessions/{session_id}/messages:
    get:
      summary: Get conversation history
      parameters:
        - name: session_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Message history

  /api/v1/attractions/{attraction_id}:
    get:
      summary: Get attraction details by ID
      parameters:
        - name: attraction_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Attraction details

  /api/v1/attractions/search:
    post:
      summary: Direct attraction search (bypassing LLM)
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SearchRequest'
      responses:
        '200':
          description: Search results

  /api/v1/evaluation/run:
    post:
      summary: Run RAG evaluation (admin only)
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/EvaluationRequest'
      responses:
        '200':
          description: Evaluation results

components:
  schemas:
    QueryRequest:
      type: object
      required:
        - query
      properties:
        query:
          type: string
          description: Natural language query
        session_id:
          type: string
          description: Session ID for multi-turn conversations
        language:
          type: string
          enum: [zh, en, ja, auto]
          default: auto
          description: Preferred response language

    QueryResponse:
      type: object
      properties:
        response:
          type: string
          description: Formatted markdown response
        sources:
          type: array
          items:
            $ref: '#/components/schemas/Source'
        unavailable_info:
          type: array
          items:
            type: string
          description: Requested information not available
        metadata:
          $ref: '#/components/schemas/ResponseMetadata'

    Source:
      type: object
      properties:
        id:
          type: string
        name:
          type: string
        url:
          type: string

    ResponseMetadata:
      type: object
      properties:
        query_time_ms:
          type: number
        retrieval_time_ms:
          type: number
        generation_time_ms:
          type: number
        total_time_ms:
          type: number
        language_detected:
          type: string
        intent:
          type: string
```

---

## RAG Pipeline Design

### Chunking Strategy

```python
class ChunkingConfig:
    strategy: Literal["semantic", "fixed", "hybrid"] = "semantic"
    chunk_size: int = 512  # tokens
    chunk_overlap: int = 50  # tokens
    respect_boundaries: bool = True  # Don't split mid-sentence
```

**Design Decision**: Use semantic chunking that respects document structure:
- Each attraction document is a natural chunk unit
- For long descriptions, split at paragraph boundaries
- Preserve metadata with each chunk

### Retrieval Strategy

```python
class RetrievalConfig:
    top_k: int = 10
    similarity_threshold: float = 0.7
    hybrid_weights: tuple[float, float] = (0.7, 0.3)  # (semantic, keyword)
    rerank: bool = True
    rerank_top_n: int = 5
```

**Hybrid Search Implementation**:
1. Vector similarity search using cosine distance
2. BM25 keyword matching on name, location, and type fields
3. Weighted fusion of results
4. Optional reranking using cross-encoder

### Generation Strategy

**Prompt Template**:
```
You are a helpful assistant providing information about Japanese tourist attractions.

IMPORTANT RULES:
1. ONLY use information from the provided context documents
2. If specific information (opening hours, fees, access) is NOT in the context, explicitly state "Information not available"
3. NEVER fabricate, guess, or infer information not explicitly stated
4. Cite sources using [1], [2] notation for factual claims
5. Respond in the same language as the user's query

Context Documents:
{context}

User Query: {query}

Response:
```

---

## Evaluation Framework Design

### RAGAS Integration

```python
class RAGASConfig:
    metrics: list[str] = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
    llm_model: str = "gpt-4"
    batch_size: int = 10
    raise_on_error: bool = False
```

### Evaluation Workflow

```mermaid
graph LR
    A[Test Dataset] --> B[Run Queries]
    B --> C[Collect Results]
    C --> D[RAGAS Evaluation]
    D --> E[Generate Report]
    E --> F[Identify Issues]
    F --> G[Optimize Pipeline]
    G --> B
```

### Continuous Evaluation

- Automated evaluation runs on schedule (daily/weekly)
- A/B testing support for configuration changes
- Alert thresholds for metric degradation
- Dashboard for monitoring trends

---

## Configuration Management

### Pipeline Configuration

```python
class PipelineConfig:
    # Query Parser
    language_detection: Literal["auto", "manual"] = "auto"
    default_language: str = "en"
    
    # Retriever
    vector_db_url: str
    embedding_model: str = "BAAI/bge-m3"
    top_k: int = 10
    similarity_threshold: float = 0.7
    hybrid_weights: tuple[float, float] = (0.7, 0.3)
    
    # Generator
    llm_model: str = "gpt-4"
    max_tokens: int = 2000
    temperature: float = 0.3
    
    # Agent
    max_retrieval_iterations: int = 3
    max_regeneration_attempts: int = 2
    
    # Evaluation
    evaluation_enabled: bool = True
    evaluation_schedule: str = "0 2 * * *"  # Daily at 2 AM
```

### Environment Configuration

```yaml
# config/production.yaml
pipeline:
  vector_db_url: "${QDRANT_URL}"
  embedding_model: "BAAI/bge-m3"
  llm_model: "gpt-4"
  
agent:
  max_retrieval_iterations: 3
  max_regeneration_attempts: 2
  
evaluation:
  enabled: true
  schedule: "0 2 * * *"
```

---

## Deployment Considerations

### Container Architecture

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Scaling Strategy

- Horizontal scaling for API servers
- Qdrant cluster for vector database
- Redis for session caching
- Async processing for evaluation jobs

### Monitoring

- Prometheus metrics for API performance
- Structured logging with correlation IDs
- RAG metric dashboards
- Alert on faithfulness degradation

---

## References

- [RAGAS Evaluation Framework](https://docs.ragas.io/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [Qdrant Vector Database](https://qdrant.tech/documentation/)
- [Agentic RAG Patterns](https://langcopilot.com/posts/2025-09-10-what-is-agentic-rag-complete-guide)
