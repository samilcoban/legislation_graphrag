# Quick Start Guide

Get your Turkish Legislation GraphRAG system running in 5 steps!

## Prerequisites

- ✅ Conda installed
- ✅ Docker installed (for databases)
- ✅ 218 PDF files in `texts/` folder
- ✅ ~20GB free disk space
- ✅ Internet connection (for initial setup)

## Step 1: Install Dependencies (5 minutes)

```bash
# Activate the graph environment
conda activate graph

# Install all dependencies
./setup.sh
```

This installs:
- PDF processing libraries
- Neo4j and Qdrant clients
- Sentence transformers
- llama-cpp-python (with CUDA support)
- FastAPI and utilities

## Step 2: Start Databases (2 minutes)

### Neo4j
```bash
docker run -d \
    --name neo4j \
    -p 7474:7474 -p 7687:7687 \
    -e NEO4J_AUTH=neo4j/mevzuat2024 \
    neo4j:latest
```

### Qdrant
```bash
docker run -d \
    --name qdrant \
    -p 6333:6333 \
    qdrant/qdrant:latest
```

### Verify
```bash
python scripts/setup_databases.py
```

You should see:
```
✓ Neo4j is running
✓ Qdrant is running
```

## Step 3: Download LLM Model (10-30 minutes)

Choose one option:

### Option A: Turkish-Llama-8B Q4 (Recommended - 4.7GB)
```bash
mkdir -p models
cd models

# Fast download with wget
wget https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q4_K_M.gguf

cd ..
```

### Option B: Turkish-Llama-8B Q8 (Better Quality - 8.5GB)
```bash
mkdir -p models
cd models

wget https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q8_0.gguf

cd ..
```

### Update Config
Edit `config/config.yaml`:
```yaml
llm:
  model_path: "models/turkish-llama-8b.Q4_K_M.gguf"  # or Q8_0
```

## Step 4: Index Documents (30-60 minutes)

Process all 218 legislation PDFs:

```bash
python scripts/index_documents.py
```

**What happens:**
1. ✓ Converts PDFs to Markdown
2. ✓ Extracts cross-references
3. ✓ Chunks documents (preserving structure)
4. ✓ Generates embeddings (multilingual-e5-large)
5. ✓ Builds knowledge graph (Neo4j)
6. ✓ Indexes vectors (Qdrant)

**Progress indicators:**
```
═══ Mevzuat Belgeleri İndeksleme ═══

✓ 218 PDF dosyası bulundu

[████████████████████] PDF'ler Markdown'a dönüştürülüyor...
✓ 218 belge işlendi

[████████████████████] Referanslar çıkarılıyor...
✓ 1,234 referans bulundu

[████████████████████] Belgeler parçalanıyor...
✓ 12,456 parça oluşturuldu

[████████████████████] Embedding'ler oluşturuluyor...
✓ Embedding'ler oluşturuldu

[████████████████████] Vektör veritabanına indeksleniyor...
✓ Vektör veritabanına indekslendi

[████████████████████] Bilgi grafiği oluşturuluyor...
✓ Bilgi grafiği oluşturuldu

═══ İndeksleme Tamamlandı ═══
```

## Step 5: Start Querying! (Instant)

```bash
python src/cli.py
```

### Try These Questions:

```
Tüketici kimdir?
Satıcının yükümlülükleri nelerdir?
Gümrük vergisi nasıl hesaplanır?
İhracatta hangi belgeler gereklidir?
Esnaf ve sanatkar kimdir?
```

### CLI Commands:

- `/help` - Show help
- `/status` - System status
- `/strategy hybrid` - Use hybrid retrieval (default)
- `/strategy vector` - Use vector-only retrieval
- `/strategy graph` - Use graph-only retrieval
- `/exit` - Quit

## Troubleshooting

### "Neo4j connection failed"
```bash
# Check if running
docker ps | grep neo4j

# Restart if needed
docker restart neo4j

# Check logs
docker logs neo4j
```

### "Qdrant connection failed"
```bash
# Check if running
docker ps | grep qdrant

# Restart if needed
docker restart qdrant

# Check logs
docker logs qdrant
```

### "Model file not found"
```bash
# Verify model exists
ls -lh models/

# Check path in config
cat config/config.yaml | grep model_path
```

### "Out of memory during indexing"
Edit `config/config.yaml`:
```yaml
embeddings:
  batch_size: 16  # Reduce from 32

processing:
  chunk_size: 256  # Reduce from 512
```

### "Slow inference"
Edit `config/config.yaml`:
```yaml
llm:
  n_gpu_layers: 30  # Increase if you have VRAM
  # OR
  n_gpu_layers: 0   # Use CPU only
```

## Next Steps

### Explore the System

**View Knowledge Graph:**
1. Open http://localhost:7474
2. Login: neo4j / mevzuat2024
3. Run query:
```cypher
MATCH (d:Document)-[r:REFERENCES]->(t:Document)
RETURN d, r, t
LIMIT 25
```

**View Vector Database:**
1. Open http://localhost:6333/dashboard
2. Browse collection: `legislation_chunks`
3. View indexed documents

### Customize

**Change Embedding Model:**
```yaml
embeddings:
  model_name: "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
```

**Adjust Retrieval:**
```yaml
retrieval:
  vector_top_k: 30      # More initial results
  final_top_k: 10       # More final results
  min_similarity_score: 0.3  # Lower threshold
```

**Tune LLM:**
```yaml
llm:
  temperature: 0.5      # More creative
  max_tokens: 2048      # Longer responses
```

### Add More Documents

1. Add PDFs to `texts/` folder
2. Run indexing again:
```bash
python scripts/index_documents.py
```

**Note:** This will re-index everything. For incremental indexing, see advanced documentation.

## Performance Expectations

**Your Hardware (i7-8750H, 31GB RAM, GTX 1650 4GB):**

- **Indexing**: ~45 minutes for 218 documents
- **Query Time**: 5-10 seconds per question
- **Memory Usage**: ~8GB RAM, ~3GB VRAM
- **Concurrent Users**: 1-2 (local use)

## System Requirements Summary

| Component | Requirement | Your System |
|-----------|-------------|-------------|
| CPU | 4+ cores | ✅ 6 cores |
| RAM | 8GB+ | ✅ 31GB |
| GPU | Optional | ✅ GTX 1650 |
| Disk | 20GB+ | ✅ |
| OS | Linux/Mac/Windows | ✅ Linux |

## Getting Help

**Check Logs:**
```bash
# Application logs
tail -f logs/mevzuat.log

# Database logs
docker logs neo4j
docker logs qdrant
```

**System Status:**
```bash
# From CLI
/status

# Or programmatically
python -c "from src.query_engine import QueryEngine; e = QueryEngine(); print(e.get_system_status())"
```

**Common Issues:**
- See `README.md` Troubleshooting section
- Check `docs/ARCHITECTURE.md` for technical details
- Review configuration in `config/config.yaml`

---

**You're all set! 🎉**

Start asking questions about Turkish legislation and get accurate, cited answers!
