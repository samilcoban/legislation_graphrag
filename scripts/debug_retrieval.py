import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import yaml
from vector.vector_store import VectorStore
from vector.embeddings import EmbeddingsGenerator

def debug_search():
    # Load config
    with open("config/config.yaml") as f:
        config = yaml.safe_load(f)
    
    print("Loading embeddings model...")
    embeddings_gen = EmbeddingsGenerator(
        model_name=config['embeddings']['model_name'],
        device=config['embeddings']['device']
    )
    
    print("Connecting to vector store...")
    vector_store = VectorStore(
        path=config['qdrant']['path'],
        collection_name=config['qdrant']['collection_name']
    )
    
    query = "perakende işletme nasıl açılır"
    print(f"\nQuery: {query}")
    
    # Generate embedding
    query_emb = embeddings_gen.encode(query)
    
    # Search
    results = vector_store.search(query_emb, top_k=10)
    
    print(f"\nFound {len(results)} results:")
    for i, res in enumerate(results):
        print(f"\n{i+1}. Doc: {res['metadata'].get('doc_id')} (Score: {res['score']:.4f})")
        print(f"   Title: {res['metadata'].get('title')}")
        print(f"   Text preview: {res['text'][:150]}...")

if __name__ == "__main__":
    debug_search()
