# Implementation Plan: Japan Tourist Attractions Encyclopedia

## Overview

This implementation plan covers the development of an AI-powered interactive system for Japanese tourist attractions using LangGraph for agentic workflow orchestration and RAG (Retrieval-Augmented Generation) architecture. The system supports multi-language queries (Chinese, English, Japanese) and ensures faithful, grounded responses.

**Technology Stack:**
- Language: Python 3.11+
- Framework: FastAPI
- Workflow Orchestration: LangGraph
- Vector Database: Qdrant
- LLM: OpenAI GPT-4 / Qwen
- Embedding Model: BAAI/bge-m3
- Evaluation: RAGAS
- Testing: pytest, Hypothesis (property-based testing)

---

## Tasks

- [ ] 1. Project initialization and infrastructure setup
  - [ ] 1.1 Initialize Python project with dependency management
    - Create pyproject.toml with project metadata and dependencies
    - Configure pytest, mypy, ruff for code quality
    - Set up .python-version and .venv
    - _Requirements: 8.1, 8.2_

  - [ ] 1.2 Create project directory structure
    - Create src/japan_tourist/ package structure
    - Create subdirectories: models/, parsers/, retrievers/, generators/, agents/, api/, evaluation/
    - Create tests/ directory with unit/ and integration/ subdirectories
    - Create config/ directory for configuration files
    - _Requirements: 8.1_

  - [ ] 1.3 Set up configuration management
    - Implement PipelineConfig using pydantic-settings
    - Create config/default.yaml with default configuration values
    - Create config/production.yaml template with environment variable placeholders
    - Implement configuration loading with environment variable support
    - _Requirements: 7.1, 7.2_

  - [ ] 1.4 Set up logging and monitoring infrastructure
    - Configure structured logging with correlation IDs
    - Implement logging formatters for JSON output
    - Set up log level configuration
    - _Requirements: 7.5_

- [ ] 2. Implement core data models
  - [ ] 2.1 Create base models and types
    - Implement MultiLanguageText model with language fallback
    - Implement Coordinates, Location models
    - Implement OpeningHours, AdmissionFee, AccessInfo models
    - Implement SeasonalInfo, AccessibilityInfo models
    - _Requirements: 4.1, 4.3, 4.5_

  - [ ] 2.2 Implement AttractionDocument model
    - Create AttractionDocument Pydantic model with all fields from design
    - Implement validation for required vs optional fields
    - Add JSON schema example for documentation
    - _Requirements: 4.1, 8.4_

  - [ ]* 2.3 Write property tests for data models
    - **Property 13: Embedding Dimension Consistency**
    - **Validates: Requirements 2.2, 8.3**
    - Test that embedding vectors have correct dimension

  - [ ] 2.4 Implement conversation models
    - Create ConversationSession model
    - Create ConversationMessage model
    - Create ConversationContext model for multi-turn conversations
    - _Requirements: 1.4, 3.4_

  - [ ] 2.5 Implement query-related models
    - Create Entity model with type and normalized_value
    - Create QueryIntent enum
    - Create ParsedQuery model
    - Create SearchQuery model
    - _Requirements: 9.1, 9.4, 9.5_

  - [ ] 2.6 Implement response models
    - Create Claim model for claim tracking
    - Create GeneratedResponse model with claims and unavailable_info
    - Create FaithfulnessResult model
    - Create FormattedResponse, ResponseSection, Citation models
    - _Requirements: 5.1, 5.2, 5.6_

  - [ ] 2.7 Implement retrieval and evaluation models
    - Create RetrievalResult model
    - Create RelevanceGrade model
    - Create VectorDocument model for Qdrant storage
    - Create EvaluationCase, EvaluationResult, EvaluationReport models
    - _Requirements: 2.1, 6.1, 6.4_

- [ ] 3. Implement Query Parser
  - [ ] 3.1 Implement language detection
    - Integrate langdetect for automatic language detection
    - Implement LLM-based fallback for ambiguous cases
    - Add language validation for zh/en/ja support
    - _Requirements: 1.2, 9.1_

  - [ ] 3.2 Implement entity extraction
    - Create entity extraction logic for location names
    - Implement attraction type entity extraction
    - Implement temporal reference extraction
    - Normalize extracted entity values
    - _Requirements: 9.1_

  - [ ] 3.3 Implement intent classification
    - Create QueryIntent enum with all intent types
    - Implement few-shot prompting for intent classification
    - Create language-specific examples for zh/en/ja
    - _Requirements: 9.2_

  - [ ] 3.4 Implement QueryParser class
    - Create QueryParser class with parse() method
    - Implement conversation context handling for multi-turn
    - Add confidence scoring for parsed results
    - Handle ambiguous queries with clarification requests
    - _Requirements: 1.3, 1.4, 9.4_

  - [ ]* 3.5 Write property tests for Query Parser
    - **Property 1: Query Parsing Completeness**
    - **Validates: Requirements 9.1, 9.2, 9.4**
    - Test that all parsed queries have intent, entities, constraints

  - [ ]* 3.6 Write property tests for Query Parsing Round-Trip
    - **Property 2: Query Parsing Round-Trip**
    - **Validates: Requirements 9.4**
    - Test semantic equivalence after parse and format

  - [ ] 3.7 Write unit tests for Query Parser
    - Test Chinese query parsing with location entities
    - Test English query parsing with temporal references
    - Test Japanese query parsing with attraction types
    - Test ambiguous query detection
    - Test multi-turn context handling
    - _Requirements: 1.2, 1.3, 9.1_

- [ ] 4. Implement Search Query Generator
  - [ ] 4.1 Implement query expansion
    - Create tourism-specific synonym dictionaries for zh/en/ja
    - Implement expand_with_synonyms() method
    - Handle language-specific expansion rules
    - _Requirements: 9.3_

  - [ ] 4.2 Implement SearchQueryGenerator class
    - Create SearchQueryGenerator with generate() method
    - Implement hybrid weight configuration per intent type
    - Implement dynamic top_k based on query complexity
    - Format queries compatible with Qdrant interface
    - _Requirements: 9.3, 9.5_

  - [ ]* 4.3 Write property tests for Search Query Generator
    - **Property 20: Search Query Generator Idempotence**
    - **Validates: Requirements 9.3, 9.5**
    - Test that applying generator twice produces equivalent queries

  - [ ] 4.4 Write unit tests for Search Query Generator
    - Test query expansion with synonyms
    - Test hybrid weight configuration
    - Test query formatting for Qdrant
    - _Requirements: 9.3, 9.5_

- [ ] 5. Implement Retriever
  - [ ] 5.1 Implement Qdrant client wrapper
    - Create VectorDatabase interface class
    - Implement connection management for Qdrant
    - Create collection initialization with proper schema
    - Implement payload schema configuration
    - _Requirements: 2.1, 2.2_

  - [ ] 5.2 Implement hybrid search
    - Implement vector similarity search using cosine distance
    - Implement BM25 keyword matching
    - Implement weighted fusion of semantic and keyword results
    - Add pre-filtering by language and region
    - _Requirements: 2.4_

  - [ ] 5.3 Implement Retriever class
    - Create Retriever with retrieve() and batch_retrieve() methods
    - Implement result deduplication by document ID
    - Add query time tracking
    - Implement similarity threshold filtering
    - _Requirements: 2.1, 2.3, 2.5_

  - [ ]* 5.4 Write property tests for Retriever
    - **Property 3: Retrieval Correctness**
    - **Validates: Requirements 2.1, 2.3**
    - Test top-k count and threshold compliance

  - [ ]* 5.5 Write property tests for Retrieval Consistency
    - **Property 4: Retrieval Consistency**
    - **Validates: Requirements 2.1**
    - Test identical results for identical queries

  - [ ]* 5.6 Write property tests for Hybrid Search Weights
    - **Property 5: Hybrid Search Weight Normalization**
    - **Validates: Requirements 2.4**
    - Test that weights sum to 1.0

  - [ ] 5.7 Write unit tests for Retriever
    - Test hybrid search with various weight configurations
    - Test pre-filtering by prefecture and city
    - Test result deduplication
    - Test empty result handling
    - _Requirements: 2.1, 2.4_

- [ ] 6. Implement Relevance Grader
  - [ ] 6.1 Implement RelevanceGrader class
    - Create RelevanceGrader with grade() method
    - Implement LLM-based grading with structured output
    - Add configurable threshold per intent type
    - Generate refinement suggestions for iterative retrieval
    - _Requirements: 3.3_

  - [ ] 6.2 Write unit tests for Relevance Grader
    - Test grading with relevant documents
    - Test grading with irrelevant documents
    - Test refinement suggestion generation
    - _Requirements: 3.3_

- [ ] 7. Implement Generator
  - [ ] 7.1 Implement prompt templates
    - Create system prompt with faithfulness rules
    - Create language-specific prompt variations
    - Implement citation format instructions
    - _Requirements: 5.1, 5.2, 5.6_

  - [ ] 7.2 Implement Generator class
    - Create Generator with generate() method
    - Implement structured generation with claim extraction
    - Track unavailable information explicitly
    - Generate language-matched responses
    - _Requirements: 5.1, 5.4, 5.6, 5.7_

  - [ ] 7.3 Write unit tests for Generator
    - Test response generation with complete information
    - Test response generation with partial information
    - Test response generation with conflicting information
    - Test multi-language response generation
    - Test citation insertion
    - _Requirements: 5.1, 5.2, 5.5, 5.6_

- [ ] 8. Implement Hallucination Detector
  - [ ] 8.1 Implement HallucinationDetector class
    - Create HallucinationDetector with check() method
    - Implement claim-by-claim verification
    - Integrate NLI model for entailment checking
    - Add configurable strictness threshold
    - _Requirements: 5.4, 5.6_

  - [ ]* 8.2 Write property tests for Response Faithfulness
    - **Property 8: Response Faithfulness**
    - **Validates: Requirements 5.1, 5.4, 5.6**
    - Test that all claims are grounded, no contradictions

  - [ ]* 8.3 Write property tests for Information Availability Honesty
    - **Property 9: Information Availability Honesty**
    - **Validates: Requirements 4.6, 5.7**
    - Test "not available" stated for missing information

  - [ ]* 8.4 Write property tests for Conflict Acknowledgment
    - **Property 10: Conflict Acknowledgment**
    - **Validates: Requirements 5.5**
    - Test discrepancy acknowledgment for conflicting info

  - [ ] 8.5 Write unit tests for Hallucination Detector
    - Test faithful response detection
    - Test ungrounded claim detection
    - Test contradiction detection
    - _Requirements: 5.4, 5.6_

- [ ] 9. Implement Response Formatter
  - [ ] 9.1 Implement ResponseFormatter class
    - Create ResponseFormatter with format() method
    - Implement detailed format for specific attraction queries
    - Implement summary format for regional exploration
    - Implement list format for multiple attractions
    - _Requirements: 10.1, 10.4_

  - [ ] 9.2 Implement citation formatting
    - Generate consistent citation format [1], [2]
    - Link citations to source documents
    - Create Source objects with id, name, url
    - _Requirements: 5.2, 10.2_

  - [ ]* 9.3 Write property tests for Citation Presence
    - **Property 11: Citation Presence**
    - **Validates: Requirements 5.2, 10.2**
    - Test citations present for all factual claims

  - [ ]* 9.4 Write property tests for Response Format Validity
    - **Property 12: Response Format Validity**
    - **Validates: Requirements 10.1, 10.3, 10.5**
    - Test markdown parsing, sections, list formatting

  - [ ] 9.5 Write unit tests for Response Formatter
    - Test detailed format output
    - Test summary format output
    - Test list format for multiple attractions
    - Test citation formatting
    - _Requirements: 10.1, 10.2, 10.3, 10.5_

- [ ] 10. Checkpoint - Core components complete
  - Ensure all core component tests pass, ask the user if questions arise.

- [ ] 11. Implement LangGraph Agent
  - [ ] 11.1 Define AgentState
    - Create AgentState TypedDict with all required fields
    - Define state fields: query, session_id, parsed_query, search_queries, etc.
    - Add iteration_count and metadata fields
    - _Requirements: 3.1, 3.4_

  - [ ] 11.2 Implement agent nodes
    - Implement query_analysis node
    - Implement query_formulation node
    - Implement retrieval node
    - Implement relevance_grading node
    - Implement response_generation node
    - Implement faithfulness_check node
    - Implement response_formatting node
    - _Requirements: 3.1, 3.2, 3.5_

  - [ ] 11.3 Implement conditional edges
    - Implement retrieval_needed condition
    - Implement results_relevant condition
    - Implement response_faithful condition
    - Implement iteration limit checks (max 3 retrieval, max 2 regeneration)
    - _Requirements: 3.3_

  - [ ] 11.4 Build LangGraph state machine
    - Create StateGraph with all nodes
    - Add conditional edges for workflow branching
    - Define entry and exit points
    - Compile graph with checkpointer for session persistence
    - _Requirements: 3.1, 3.4_

  - [ ] 11.5 Implement LangGraphAgent class
    - Create LangGraphAgent with invoke() method
    - Implement session state persistence
    - Add error handling and graceful degradation
    - Implement conversation context management
    - _Requirements: 1.4, 3.1, 3.4_

  - [ ]* 11.6 Write property tests for Agent State Consistency
    - **Property 6: Agent State Consistency**
    - **Validates: Requirements 1.4, 3.1, 3.4**
    - Test state reachability and context preservation

  - [ ]* 11.7 Write property tests for Iterative Retrieval Bounds
    - **Property 7: Iterative Retrieval Bounds**
    - **Validates: Requirements 3.3**
    - Test iteration count <= 3

  - [ ] 11.8 Write unit tests for LangGraph Agent
    - Test full query flow
    - Test iterative retrieval scenario
    - Test multi-turn conversation
    - Test error handling and degradation
    - _Requirements: 3.1, 3.3, 3.4_

- [ ] 12. Implement Data Ingestion Pipeline
  - [ ] 12.1 Implement document ingestion service
    - Create DocumentIngester class
    - Support JSON, CSV, and plain text formats
    - Implement batch processing for large document sets
    - Track ingestion progress and errors
    - _Requirements: 8.1, 8.2_

  - [ ] 12.2 Implement embedding generation
    - Integrate BAAI/bge-m3 embedding model
    - Implement batch embedding for efficiency
    - Cache embeddings to avoid regeneration
    - _Requirements: 8.3_

  - [ ] 12.3 Implement document storage
    - Store documents in Qdrant with embeddings
    - Preserve all metadata fields
    - Implement upsert logic for updates
    - _Requirements: 8.4, 8.5_

  - [ ]* 12.4 Write property tests for Document Deduplication
    - **Property 14: Document Ingestion Deduplication**
    - **Validates: Requirements 8.5**
    - Test single entry after double ingestion

  - [ ]* 12.5 Write property tests for Metadata Preservation
    - **Property 15: Metadata Preservation**
    - **Validates: Requirements 8.4**
    - Test metadata fields preserved after ingestion

  - [ ] 12.6 Write unit tests for Data Ingestion
    - Test JSON ingestion
    - Test CSV ingestion
    - Test embedding generation
    - Test document update without duplication
    - _Requirements: 8.1, 8.2, 8.3, 8.5_

- [ ] 13. Checkpoint - Agent and data pipeline complete
  - Ensure all agent and data pipeline tests pass, ask the user if questions arise.

- [ ] 14. Implement FastAPI Application
  - [ ] 14.1 Create FastAPI app structure
    - Initialize FastAPI application with metadata
    - Configure CORS middleware
    - Set up exception handlers
    - Add request correlation middleware
    - _Requirements: 1.1_

  - [ ] 14.2 Implement dependency injection
    - Create dependency injection container
    - Configure LangGraphAgent as singleton
    - Configure Qdrant client as singleton
    - Configure LLM client as singleton
    - _Requirements: 3.1_

  - [ ] 14.3 Implement /api/v1/query endpoint
    - Create QueryRequest and QueryResponse schemas
    - Implement POST handler with agent invocation
    - Add request validation and error handling
    - Track timing metadata
    - _Requirements: 1.1, 1.2_

  - [ ] 14.4 Implement session management endpoints
    - Implement POST /api/v1/sessions for session creation
    - Implement GET /api/v1/sessions/{session_id}/messages for history
    - Add session persistence (Redis or in-memory)
    - _Requirements: 1.4_

  - [ ] 14.5 Implement attraction endpoints
    - Implement GET /api/v1/attractions/{attraction_id}
    - Implement POST /api/v1/attractions/search for direct search
    - Add pagination support
    - _Requirements: 4.1, 4.2_

  - [ ] 14.6 Write unit tests for API endpoints
    - Test query endpoint with various queries
    - Test session management
    - Test attraction search
    - Test error responses
    - _Requirements: 1.1, 1.4, 4.1_

- [ ] 15. Implement Evaluation Framework
  - [ ] 15.1 Implement RAGAS integration
    - Create RAGASConfig class
    - Integrate RAGAS metrics: Faithfulness, AnswerRelevancy, ContextPrecision, ContextRecall
    - Configure LLM for evaluation
    - _Requirements: 6.1, 6.2, 6.3_

  - [ ] 15.2 Implement RAGASEvaluator class
    - Create evaluate() method for running evaluations
    - Implement generate_report() for comprehensive reports
    - Add batch evaluation support
    - Track metric thresholds and alerts
    - _Requirements: 6.4, 6.5_

  - [ ] 15.3 Implement evaluation API endpoint
    - Implement POST /api/v1/evaluation/run
    - Add authentication for admin-only access
    - Return evaluation results with metrics
    - _Requirements: 6.4_

  - [ ] 15.4 Create test dataset
    - Curate 100+ queries across zh/en/ja languages
    - Create ground truth answers for reference metrics
    - Cover diverse query types: specific, regional, comparison, practical
    - _Requirements: 6.1, 6.5_

  - [ ]* 15.5 Write property tests for Evaluation Metric Bounds
    - **Property 16: Evaluation Metric Bounds**
    - **Validates: Requirements 6.1, 6.2, 6.3**
    - Test metric values in valid ranges [0, 1]

  - [ ] 15.6 Write unit tests for Evaluation Framework
    - Test RAGAS metric computation
    - Test report generation
    - Test batch evaluation
    - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [ ] 16. Implement multi-language support
  - [ ] 16.1 Implement language-specific response generation
    - Ensure response language matches query language
    - Implement language fallback logic
    - Handle mixed-language queries
    - _Requirements: 1.2_

  - [ ]* 16.2 Write property tests for Multi-Language Support
    - **Property 17: Multi-Language Support**
    - **Validates: Requirements 1.2**
    - Test processing and response in zh/en/ja

  - [ ]* 16.3 Write property tests for Response Completeness
    - **Property 18: Response Completeness**
    - **Validates: Requirements 4.1**
    - Test name, location, description present for specific queries

  - [ ]* 16.4 Write property tests for Accessibility Information Inclusion
    - **Property 19: Accessibility Information Inclusion**
    - **Validates: Requirements 4.5**
    - Test accessibility details included when available

- [ ] 17. Checkpoint - API and evaluation complete
  - Ensure all API and evaluation tests pass, ask the user if questions arise.

- [ ] 18. Integration testing
  - [ ] 18.1 Implement end-to-end integration tests
    - Test full query flow: query → parsed → retrieved → generated → formatted
    - Test iterative retrieval with refined queries
    - Test multi-turn conversation with context
    - Test evaluation pipeline execution
    - _Requirements: 1.1, 3.1, 3.3, 6.4_

  - [ ] 18.2 Implement error scenario tests
    - Test query parsing error handling
    - Test retrieval error with fallback
    - Test no relevant documents scenario
    - Test generation error with template fallback
    - _Requirements: 5.3, 5.7_

  - [ ] 18.3 Implement performance tests
    - Test retrieval latency < 500ms
    - Test query parsing < 2 seconds
    - Test concurrent request handling
    - _Requirements: 1.1, 2.5_

- [ ] 19. Final checkpoint - All tests pass
  - Ensure all tests pass, ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- The implementation follows Python best practices with type hints and Pydantic models
- All code should be async-compatible for optimal performance

## Requirements Coverage Summary

| Requirement | Tasks |
|-------------|-------|
| 1.1-1.4 Natural Language Query Processing | 3.4, 11.5, 14.3, 14.4 |
| 2.1-2.5 Semantic Search and Retrieval | 5.1-5.3, 5.7 |
| 3.1-3.5 Agentic RAG Workflow | 11.1-11.5, 11.8 |
| 4.1-4.6 Tourist Attraction Information Display | 2.1, 2.2, 14.5, 16.3, 16.4 |
| 5.1-5.7 Response Quality and Faithfulness | 7.1-7.3, 8.1-8.5, 9.1-9.5 |
| 6.1-6.5 RAG Pipeline Evaluation | 15.1-15.6 |
| 7.1-7.5 RAG Optimization | 1.3, 15.2 |
| 8.1-8.5 Data Ingestion and Management | 12.1-12.6 |
| 9.1-9.5 Query Parser and Search Query Generator | 3.1-3.7, 4.1-4.4 |
| 10.1-10.5 Response Formatter | 9.1-9.5 |
