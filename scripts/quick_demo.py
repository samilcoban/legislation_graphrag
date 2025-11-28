#!/usr/bin/env python3
"""
Quick Demo Script - Index and Test Retrieval (No LLM Required)

This demonstrates the GraphRAG system without needing an LLM model.
Perfect for offline demos!
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from processing.pdf_processor import PDFProcessor
from processing.reference_extractor import ReferenceExtractor
from vector.embeddings import EmbeddingsGenerator
from vector.vector_store import VectorStore
from graph.embedded_graph import GraphBuilder
import yaml

print("\n" + "="*60)
print("  GraphRAG Legislation System - Quick Demo")
print("  (Offline Mode - No LLM Required)")
print("="*60 + "\n")

# Load config
with open("config/config.yaml") as f:
    config = yaml.safe_load(f)

# Step 1: Process a few sample PDFs (not all 218 for quick demo)
print("📄 Step 1: Processing sample PDFs...")
pdf_dir = Path("texts")
pdf_files = list(pdf_dir.glob("*.pdf"))[:5]  # Just 5 for quick demo

processor = PDFProcessor()
documents = {}

for pdf in pdf_files:
    print(f"  - {pdf.name}")
    markdown, metadata = processor.process_pdf(pdf, save=False)
    documents[pdf.stem] = (markdown, metadata)

print(f"✓ Processed {len(documents)} documents\n")

# Step 2: Extract references
print("🔗 Step 2: Extracting cross-references...")
extractor = ReferenceExtractor()
all_refs = []

for doc_name, (text, _) in documents.items():
    refs = extractor.extract_references(text, doc_name)
    all_refs.extend(refs)

print(f"✓ Found {len(all_refs)} references\n")

# Step 3: Generate embeddings
print("🧠 Step 3: Generating embeddings...")
print("  (This may take a minute on first run - downloading model)")

embeddings_gen = EmbeddingsGenerator(
    model_name=config['embeddings']['model_name'],
    device="cpu",  # Use CPU for demo
    batch_size=8
)

# Get all text chunks (simplified - no chunking for demo)
texts = [text[:1000] for text, _ in documents.values()]  # First 1000 chars
embeddings = embeddings_gen.encode(texts, show_progress=True)

print(f"✓ Generated {len(embeddings)} embeddings\n")

# Step 4: Index into vector store
print("💾 Step 4: Indexing into vector database...")
vector_store = VectorStore(
    path=config['qdrant']['path'],
    collection_name="demo_collection",
    vector_size=embeddings_gen.get_embedding_dimension()
)

vector_store.create_collection(recreate=True)

chunk_ids = list(documents.keys())
metadata_list = [{"filename": name, "title": meta.get("title", "")} 
                 for name, (_, meta) in documents.items()]

vector_store.add_chunks(
    chunk_ids=chunk_ids,
    embeddings=embeddings,
    texts=texts,
    metadata_list=metadata_list
)

print(f"✓ Indexed {len(chunk_ids)} chunks\n")

# Step 5: Build knowledge graph
print("🕸️  Step 5: Building knowledge graph...")
with GraphBuilder(path=config['neo4j']['path']) as graph_builder:
    graph_builder.clear_database()
    
    # Add documents
    for doc_name, (text, metadata) in documents.items():
        graph_builder.create_document_node(doc_name, metadata)
    
    # Add references
    graph_builder.create_reference_relationships(all_refs)
    
    stats = graph_builder.get_graph_statistics()

print(f"✓ Graph: {stats.get('node_types', {}).get('Document', 0) + stats.get('node_types', {}).get('Article', 0)} nodes\n")

# Step 6: Test retrieval
print("🔍 Step 6: Testing retrieval...")
test_query = "tüketici hakları"
print(f"  Query: '{test_query}'")

query_emb = embeddings_gen.encode_query(test_query)
results = vector_store.search(query_emb, top_k=3, min_score=0.0)

print(f"\n  Found {len(results)} relevant documents:")
for i, result in enumerate(results, 1):
    print(f"\n  {i}. {result['metadata'].get('title', 'Unknown')}")
    print(f"     Score: {result['score']:.3f}")
    print(f"     Preview: {result['text'][:150]}...")

print("\n" + "="*60)
print("✅ Demo Complete!")
print("="*60)
print("\nWhat was demonstrated:")
print("  ✓ PDF processing and metadata extraction")
print("  ✓ Cross-reference detection")
print("  ✓ Embedding generation (multilingual-e5-large)")
print("  ✓ Vector database indexing (Qdrant)")
print("  ✓ Knowledge graph construction (NetworkX)")
print("  ✓ Semantic search retrieval")
print("\nNext steps:")
print("  - Run full indexing: python scripts/index_documents.py")
print("  - Add LLM for answer generation")
print("  - Try interactive CLI: python src/cli.py")
print()
