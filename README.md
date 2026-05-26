# Japan Tourist Attractions Encyclopedia

AI-powered interactive system for Japanese tourist attractions using LangGraph and RAG (Retrieval-Augmented Generation).

## Features

- Multi-language support (Chinese, English, Japanese)
- Intelligent query parsing and intent classification
- Semantic search with hybrid retrieval
- Faithful response generation grounded in source documents
- RAG evaluation framework with RAGAS

## Technology Stack

- **Language**: Python 3.11+
- **Framework**: FastAPI
- **Workflow Orchestration**: LangGraph
- **Vector Database**: Qdrant
- **LLM**: OpenAI GPT-4 / Qwen
- **Embedding Model**: BAAI/bge-m3
- **Evaluation**: RAGAS
- **Testing**: pytest, Hypothesis (property-based testing)

## Installation

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"
```

## Configuration

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` with your configuration:
```env
OPENAI_API_KEY=your-api-key
QDRANT_URL=http://localhost:6333
```

## Running the Application

```bash
# Start the API server
uvicorn japan_tourist.api.main:app --reload

# Or using the main entry point
python -m japan_tourist
```

## API Endpoints

- `POST /api/v1/query` - Submit a natural language query
- `POST /api/v1/sessions` - Create a new conversation session
- `GET /api/v1/sessions/{session_id}/messages` - Get conversation history
- `GET /api/v1/attractions/{attraction_id}` - Get attraction details
- `POST /api/v1/attractions/search` - Direct attraction search
- `POST /api/v1/evaluation/run` - Run RAG evaluation (admin only)

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/japan_tourist --cov-report=html

# Run specific test file
pytest tests/unit/test_models.py
```

## Project Structure

```
src/japan_tourist/
├── models/          # Data models
├── parsers/         # Query parsing
├── retrievers/      # Vector database retrieval
├── generators/      # Response generation
├── agents/          # LangGraph agent
├── api/             # FastAPI endpoints
└── evaluation/      # RAG evaluation
```

## License

MIT
