#!/usr/bin/env python
"""
Script to initialize vector database with existing attraction data.

Usage:
    python scripts/init_vector_db.py
"""

import asyncio
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.japan_tourist.processors.document_processor import DocumentProcessor
from src.japan_tourist.services.vector_store import VectorStoreService


async def main():
    """Initialize vector database with sample data."""
    print("=" * 60)
    print("Initializing Vector Database")
    print("=" * 60)

    # Paths
    data_file = Path("src/data/tokyo_scenic spot.json")
    persist_dir = Path("data/chroma")

    if not data_file.exists():
        print(f"Error: Data file not found: {data_file}")
        sys.exit(1)

    # Create persist directory
    persist_dir.mkdir(parents=True, exist_ok=True)

    # Initialize services
    print("\n1. Initializing document processor...")
    processor = DocumentProcessor(chunk_size=400, overlap=50)

    print("2. Initializing vector store...")
    vector_store = VectorStoreService(
        persist_directory=str(persist_dir),
        collection_name="tokyo_attractions",
        embedding_model="text-embedding-v3",
        dashscope_api_key=None,  # Will read from DASHSCOPE_API_KEY env var
    )
    vector_store.initialize()

    # Load and process data
    print(f"\n3. Loading data from {data_file}...")
    with open(data_file, encoding="utf-8") as f:
        data = json.load(f)

    print(f"   Found {len(data)} attractions")

    # Process each attraction
    print("\n4. Processing attractions...")
    all_documents = []

    for idx, item in enumerate(data):
        try:
            if not item.get("name") or not item.get("detail"):
                continue

            # Process single attraction
            from japan_tourist.models.document import AttractionInput

            attraction = AttractionInput(**item)
            docs = processor._process_attraction(attraction)
            all_documents.extend([doc.model_dump() for doc in docs])

            if (idx + 1) % 50 == 0:
                print(f"   Processed {idx + 1}/{len(data)} attractions...")

        except Exception as e:
            print(f"   Error processing item {idx}: {e}")
            continue

    print(f"\n   Generated {len(all_documents)} documents")

    # Add to vector store
    print("\n5. Adding documents to vector store...")
    await vector_store.add_documents(all_documents)

    # Verify
    count = vector_store.get_document_count()
    print(f"\n   Total documents in store: {count}")

    # Test search
    print("\n6. Testing search...")
    results = await vector_store.search(
        query="东京有什么适合赏樱的地方？",
        top_k=3,
    )

    print(f"\n   Query: '东京有什么适合赏樱的地方？'")
    print(f"   Results: {len(results)}")
    for i, result in enumerate(results, 1):
        print(f"\n   [{i}] {result.metadata.get('name', 'Unknown')}")
        print(f"       Score: {result.score:.3f}")
        print(f"       Type: {result.metadata.get('content_type')}")

    print("\n" + "=" * 60)
    print("Vector database initialization complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
