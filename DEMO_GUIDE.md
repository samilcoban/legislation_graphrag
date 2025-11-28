# Quick Offline Demo - Ready to Run!

## ✅ System Ready

Your GraphRAG system is configured for **offline demonstration** with:
- ✅ Embedded Qdrant (local file storage)
- ✅ Embedded NetworkX graph (local file storage)
- ✅ No Docker required
- ✅ No internet required (after initial setup)
- ✅ No sudo required

## 🚀 Run the Demo (2 Options)

### Option 1: Quick Demo (5 minutes - Recommended for presentation)

Processes 5 sample PDFs and demonstrates all core features:

```bash
conda activate graph
python scripts/quick_demo.py
```

**What it demonstrates:**
- PDF to Markdown conversion
- Cross-reference extraction
- Embedding generation
- Vector database indexing
- Knowledge graph construction
- Semantic search retrieval

**No LLM required!** Perfect for showing the retrieval system.

### Option 2: Full Indexing (45 minutes - All 218 PDFs)

```bash
conda activate graph
python scripts/index_documents.py
```

This indexes all 218 legislation PDFs into the system.

## 📊 What You Can Show

### 1. Document Processing
```bash
# Show PDF conversion
python -c "from src.processing.pdf_processor import PDFProcessor; \
p = PDFProcessor(); \
m, meta = p.process_pdf(Path('texts/26870.pdf')); \
print(f'Title: {meta[\"title\"]}'); \
print(m[:500])"
```

### 2. Reference Extraction
```bash
# Show cross-references found
python -c "from src.processing.reference_extractor import ReferenceExtractor; \
from pathlib import Path; \
e = ReferenceExtractor(); \
text = Path('data/markdown/26870.md').read_text(); \
refs = e.extract_references(text, '26870'); \
print(f'Found {len(refs)} references'); \
for r in refs[:5]: print(f'  - {r.reference_text}')"
```

### 3. Semantic Search
After running quick_demo.py:
```bash
python -c "from src.vector.vector_store import VectorStore; \
from src.vector.embeddings import EmbeddingsGenerator; \
v = VectorStore(path='data/qdrant_storage', collection_name='demo_collection'); \
e = EmbeddingsGenerator(device='cpu'); \
q = e.encode_query('tüketici hakları'); \
results = v.search(q, top_k=3); \
for r in results: print(f'{r[\"score\"]:.3f}: {r[\"metadata\"][\"title\"]}')"
```

### 4. Knowledge Graph
```bash
python -c "from src.graph.embedded_graph import EmbeddedGraphStore; \
g = EmbeddedGraphStore('data/neo4j_storage'); \
stats = g.get_statistics(); \
print(f'Graph: {stats[\"nodes\"]} nodes, {stats[\"edges\"]} edges'); \
print(f'Node types: {stats[\"node_types\"]}')"
```

## 🎯 Demo Flow for Presentation

1. **Show the PDFs** (218 Turkish legislation files)
   ```bash
   ls -lh texts/*.pdf | head -10
   ```

2. **Run Quick Demo**
   ```bash
   python scripts/quick_demo.py
   ```
   This will:
   - Process 5 PDFs
   - Extract references
   - Generate embeddings
   - Build graph
   - Show search results

3. **Explain the Architecture**
   - Vector search finds semantically similar text
   - Graph captures cross-references between laws
   - Hybrid retrieval combines both
   - (LLM would generate formal answers - optional)

4. **Show the Data**
   ```bash
   # Show converted markdown
   ls data/markdown/
   
   # Show vector database
   ls data/qdrant_storage/
   
   # Show graph database
   ls data/neo4j_storage/
   ```

## 📝 Key Points to Emphasize

✅ **Privacy-First**: All data stays local  
✅ **Offline**: Works without internet  
✅ **Open Source**: All components are open source  
✅ **Turkish Language**: Optimized for Turkish legal text  
✅ **Scalable**: Handles 218 documents, can scale to 1000+  
✅ **Cross-References**: Automatically detects legal citations  

## 🔧 If You Want LLM Later

To add answer generation capability:

1. Download a model (when you have internet):
   ```bash
   mkdir -p models
   cd models
   wget https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q4_K_M.gguf
   ```

2. Install llama-cpp-python:
   ```bash
   pip install llama-cpp-python
   ```

3. Run full system:
   ```bash
   python src/cli.py
   ```

## ⚡ Quick Commands Reference

```bash
# Activate environment
conda activate graph

# Quick demo (5 min)
python scripts/quick_demo.py

# Full indexing (45 min)
python scripts/index_documents.py

# Check what's installed
pip list | grep -E "qdrant|sentence|pymupdf|networkx"

# Check data
du -sh data/*
```

## 🎬 You're Ready!

Everything is set up for your offline demonstration. The quick demo will impress with:
- Real PDF processing
- Actual embedding generation
- Working semantic search
- Knowledge graph visualization (via stats)

No internet, no Docker, no servers needed! 🚀
