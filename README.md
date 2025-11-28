# Turkish Legislation GraphRAG Q&A System

A privacy-first GraphRAG (Graph Retrieval-Augmented Generation) system for answering questions about Turkish legislation documents. The system combines vector search with knowledge graph traversal to provide accurate, cited answers from legal texts.

## Features

- **📚 PDF Processing**: Converts legislation PDFs to structured markdown
- **🔍 Semantic Search**: Vector-based similarity search using multilingual embeddings
- **🕸️ Knowledge Graph**: Neo4j graph database for cross-reference relationships
- **🤖 Local LLM**: Privacy-first inference using quantized Turkish language models
- **🔗 Hybrid Retrieval**: Combines vector search with graph expansion for comprehensive context
- **📝 Formal Responses**: Generates professional legal responses with citations
- **🌐 Turkish Language**: Optimized for Turkish legal terminology and grammar

## Architecture

```
┌─────────────┐
│   PDF Files │
│  (218 docs) │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│     Document Processing Pipeline     │
│  • PDF → Markdown Conversion        │
│  • Reference Extraction             │
│  • Intelligent Chunking             │
└──────┬──────────────────┬───────────┘
       │                  │
       ▼                  ▼
┌─────────────┐    ┌─────────────┐
│   Qdrant    │    │   Neo4j     │
│  (Vectors)  │    │   (Graph)   │
└──────┬──────┘    └──────┬──────┘
       │                  │
       └────────┬─────────┘
                ▼
       ┌────────────────┐
       │ Hybrid Retrieval│
       │   • Vector      │
       │   • Graph       │
       │   • Reranking   │
       └────────┬────────┘
                ▼
         ┌─────────────┐
         │  Local LLM  │
         │  (Turkish)  │
         └──────┬──────┘
                ▼
           ┌─────────┐
           │ Answer  │
           └─────────┘
```

## Hardware Requirements

**Minimum:**
- CPU: 4 cores
- RAM: 8GB
- GPU: Optional (CPU-only mode supported)

**Recommended (Your Setup):**
- CPU: Intel i7-8750H (6 cores, 12 threads) ✓
- RAM: 31GB ✓
- GPU: NVIDIA GTX 1650 (4GB VRAM) ✓

## Installation

### 1. Clone and Setup Environment

```bash
cd /media/samil/hdd/pythonfiles/itgm/mevzuat_project

# Activate existing 'graph' conda environment
conda activate graph

# Install dependencies
./setup.sh
```

### 2. Setup Databases

**Neo4j (Graph Database):**
```bash
# Using Docker (recommended)
docker run -d \
    --name neo4j \
    -p 7474:7474 -p 7687:7687 \
    -e NEO4J_AUTH=neo4j/mevzuat2024 \
    neo4j:latest

# Access browser: http://localhost:7474
```

**Qdrant (Vector Database):**
```bash
# Using Docker (recommended)
docker run -d \
    --name qdrant \
    -p 6333:6333 \
    qdrant/qdrant:latest

# Access dashboard: http://localhost:6333/dashboard
```

**Check database status:**
```bash
python scripts/setup_databases.py
```

### 3. Download Turkish LLM Model

Download a quantized Turkish language model (GGUF format):

**Option 1: Turkish-Llama-8b (Recommended)**
```bash
mkdir -p models
cd models

# Download Q4_K_M quantization (smaller, faster)
wget https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q4_K_M.gguf

# OR download Q8_0 quantization (larger, better quality)
wget https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q8_0.gguf
```

**Option 2: Trendyol-LLM-8B**
```bash
# Check HuggingFace for quantized versions
# Search: erdiari/turkish-quantized or Trendyol models
```

Update `config/config.yaml` with your model path:
```yaml
llm:
  model_path: "models/turkish-llama-8b.Q4_K_M.gguf"
```

### 4. Index Documents

Process and index all 218 legislation PDFs:

```bash
python scripts/index_documents.py
```

This will:
- Convert PDFs to markdown
- Extract cross-references
- Chunk documents intelligently
- Generate embeddings
- Build knowledge graph
- Index into vector database

**Expected time:** ~30-60 minutes for 218 documents

## Usage

### Interactive CLI

```bash
python src/cli.py
```

**Commands:**
- Type your question directly
- `/help` - Show help
- `/status` - System status
- `/strategy <vector|graph|hybrid>` - Change retrieval strategy
- `/exit` - Quit

**Example queries:**
```
Tüketici kimdir?
Satıcının yükümlülükleri nelerdir?
Gümrük vergisi nasıl hesaplanır?
İhracatta hangi belgeler gereklidir?
```

### Python API

```python
from src.query_engine import QueryEngine

# Initialize engine
engine = QueryEngine(config_path="config/config.yaml")

# Ask a question
result = engine.query(
    question="Tüketici kimdir?",
    strategy="hybrid",
    include_citations=True
)

print(result["answer"])
print(f"Sources: {len(result['citations'])}")

# Streaming response
for token in engine.query_stream("Satıcı tanımı nedir?"):
    print(token, end="", flush=True)

# Cleanup
engine.close()
```

## Configuration

Edit `config/config.yaml` to customize:

- **Embedding model**: Change to different multilingual model
- **LLM parameters**: Adjust temperature, context size, GPU layers
- **Retrieval settings**: Tune top-k, expansion depth, reranking
- **Chunking**: Modify chunk size and overlap

**GPU Configuration:**
```yaml
llm:
  n_gpu_layers: 20  # Increase if you have more VRAM
                     # 0 = CPU only
                     # 20-30 = Good for 4GB VRAM
                     # 40+ = For 8GB+ VRAM
```

## Project Structure

```
mevzuat_project/
├── texts/                      # 218 legislation PDF files
├── config/
│   └── config.yaml            # System configuration
├── src/
│   ├── processing/            # PDF, chunking, references
│   ├── graph/                 # Neo4j integration
│   ├── vector/                # Qdrant, embeddings
│   ├── retrieval/             # Hybrid retrieval
│   ├── llm/                   # LLM interface, prompts
│   ├── query_engine.py        # Main orchestration
│   └── cli.py                 # Interactive interface
├── scripts/
│   ├── setup_databases.py     # Database health check
│   └── index_documents.py     # Indexing pipeline
├── data/
│   └── markdown/              # Converted documents
├── models/                    # LLM models (download separately)
├── setup.sh                   # Dependency installation
└── requirements.txt           # Python dependencies
```

## Privacy & Security

✅ **Fully Local**: All processing happens on your machine  
✅ **No External APIs**: No data sent to third parties  
✅ **Open Source**: All components are open source  
✅ **Private Data Ready**: Designed for confidential documents  

## Future Enhancements

- [ ] Web UI with FastAPI
- [ ] Formal request/response templates
- [ ] Multi-document comparison
- [ ] Temporal version tracking
- [ ] Export to PDF/Word
- [ ] Advanced citation formatting

## Troubleshooting

**Out of Memory:**
- Reduce `chunk_size` in config
- Lower `n_gpu_layers` or use CPU-only
- Process documents in batches

**Slow Inference:**
- Use smaller quantization (Q4_K_M instead of Q8_0)
- Increase `n_gpu_layers` if you have VRAM
- Reduce `max_tokens` in responses

**Database Connection Errors:**
- Check if Neo4j and Qdrant are running
- Verify ports 7687 (Neo4j) and 6333 (Qdrant)
- Check credentials in config.yaml

**Poor Answer Quality:**
- Try `strategy="hybrid"` instead of vector-only
- Increase `vector_top_k` for more context
- Use better quality model (Q8_0 instead of Q4_K_M)
- Enable few-shot examples in prompts

## License

This project is for educational and research purposes. Ensure compliance with legislation copyright and usage terms.

## Acknowledgments

- **pymupdf4llm**: PDF to Markdown conversion
- **Neo4j**: Graph database
- **Qdrant**: Vector database
- **llama.cpp**: Local LLM inference
- **Sentence Transformers**: Multilingual embeddings
- **Turkish NLP Community**: Language models and resources

---

**Built with ❤️ for Turkish Legal Tech**
