# System Architecture

## Overview

The Turkish Legislation GraphRAG system combines multiple AI technologies to provide accurate, cited answers from legal documents:

1. **Document Processing**: Converts PDFs to structured data
2. **Dual Storage**: Vector database for semantics + Graph database for relationships
3. **Hybrid Retrieval**: Combines similarity search with graph traversal
4. **Local LLM**: Generates formal Turkish responses

## Components

### 1. Document Processing Pipeline

```
PDF Files → PDF Processor → Markdown → Text Chunker → Chunks
                ↓
         Reference Extractor → References
```

**PDF Processor** (`src/processing/pdf_processor.py`):
- Converts PDF to markdown using `pymupdf4llm`
- Extracts metadata (title, author, date)
- Preserves document structure

**Text Chunker** (`src/processing/text_chunker.py`):
- Splits documents into semantic chunks
- Respects article/section boundaries
- Maintains overlap for context continuity
- Preserves hierarchical metadata

**Reference Extractor** (`src/processing/reference_extractor.py`):
- Identifies cross-references using regex patterns
- Handles Turkish legal citation formats:
  - "5237 sayılı Kanun" (Law references)
  - "Madde 15" (Article references)
  - "Fıkra 2" (Clause references)
- Builds reference graph

### 2. Storage Layer

#### Vector Database (Qdrant)

```
Chunks → Embeddings Generator → Vectors → Qdrant
```

- **Purpose**: Semantic similarity search
- **Model**: `intfloat/multilingual-e5-large` (1024 dimensions)
- **Features**:
  - Cosine similarity
  - Metadata filtering
  - Fast approximate nearest neighbor search

#### Graph Database (Neo4j)

```
Documents + References → Graph Builder → Neo4j
```

**Node Types**:
- `Document`: Legislation files
- `Article`: Individual articles
- `Chunk`: Text chunks
- `Term`: Defined legal terms (future)

**Relationship Types**:
- `PART_OF`: Hierarchical structure
- `BELONGS_TO`: Chunk to article
- `REFERENCES`: Cross-document references
- `REFERENCES_ARTICLE`: Internal article references

**Example Graph Structure**:
```
(Document: Tüketici Kanunu)
    ├─ PART_OF ─> (Article: Madde 1)
    │              ├─ BELONGS_TO ─> (Chunk: "Bu Kanun...")
    │              └─ BELONGS_TO ─> (Chunk: "Amaç...")
    ├─ PART_OF ─> (Article: Madde 2)
    └─ REFERENCES ─> (Document: Gümrük Kanunu)
```

### 3. Retrieval Pipeline

#### Stage 1: Vector Search

```python
Query → Embedding → Qdrant Search → Top-K Chunks
```

- Encode query using E5 model with "query:" prefix
- Search for top-20 most similar chunks
- Filter by minimum similarity threshold (0.5)

#### Stage 2: Graph Expansion

```python
Top-K Chunks → Extract IDs → Graph Traversal → Related Chunks
```

- Get chunk IDs from vector search
- Traverse graph to find:
  - Other chunks in same article
  - Chunks from referenced documents
- Expand context with related information

#### Stage 3: Reranking

```python
All Chunks → Score Combination → Rerank → Final Top-K
```

**Scoring**:
- Vector score: 60% weight
- Graph score: 40% weight
- Boost if found in both: 1.2x multiplier

**Graph Score Calculation**:
- Same article: 0.7
- Referenced document: 0.5
- Found in both vector and graph: 0.8

#### Stage 4: Context Building

```python
Final Chunks → Group by Document → Format → Context String
```

- Group chunks by source document
- Preserve article hierarchy
- Add metadata headers
- Manage token budget (max 3000 tokens)
- Generate citations

### 4. Generation Layer

#### LLM Interface

```python
Context + Query → Prompt Template → LLM → Answer
```

**Model**: Turkish-Llama-8B or Trendyol-LLM-8B (GGUF quantized)

**Inference**:
- Uses `llama-cpp-python` for local inference
- GPU acceleration with layer offloading
- Streaming support for real-time responses

**Prompt Structure**:
```
[System Prompt: Legal expert instructions]

[Context: Retrieved legislation text]

[Query: User question]

[Response:]
```

**Generation Parameters**:
- Temperature: 0.3 (focused, deterministic)
- Top-p: 0.9 (nucleus sampling)
- Repeat penalty: 1.1 (avoid repetition)
- Max tokens: 1024

## Data Flow

### Indexing Flow

```
1. PDF Files (texts/)
   ↓
2. PDF Processor
   ↓ (markdown + metadata)
3. Reference Extractor
   ↓ (references)
4. Text Chunker
   ↓ (chunks with metadata)
5. Parallel:
   ├─> Embeddings Generator → Qdrant
   └─> Graph Builder → Neo4j
```

### Query Flow

```
1. User Query
   ↓
2. Hybrid Retriever
   ├─> Vector Search (Qdrant)
   └─> Graph Expansion (Neo4j)
   ↓ (retrieved chunks)
3. Context Builder
   ↓ (formatted context + citations)
4. Prompt Template
   ↓ (complete prompt)
5. LLM Interface
   ↓ (generated answer)
6. Response + Citations
```

## Scalability Considerations

### Current Capacity
- **Documents**: 218 legislation PDFs
- **Chunks**: ~10,000-15,000 (estimated)
- **Graph Nodes**: ~15,000-20,000
- **Vector Dimensions**: 1024

### Performance Optimizations

**Vector Search**:
- HNSW index for fast approximate search
- Metadata filtering reduces search space
- Batch embedding generation

**Graph Queries**:
- Indexed properties (document name, article number)
- Limited traversal depth (max 2 hops)
- Cypher query optimization

**LLM Inference**:
- Quantization (Q4_K_M) reduces memory
- GPU offloading (20 layers on 4GB VRAM)
- Context window management (4096 tokens)

### Scaling Up

**For More Documents** (1000+):
- Increase Qdrant collection sharding
- Add Neo4j database constraints
- Implement incremental indexing

**For Larger Models**:
- Use model quantization (Q4, Q5)
- Increase GPU layers if more VRAM
- Consider model distillation

**For Higher Throughput**:
- Add caching layer (Redis)
- Implement request batching
- Use async processing

## Design Decisions

### Why Hybrid Retrieval?

**Vector-Only Limitations**:
- Misses explicit cross-references
- No understanding of document structure
- Can't traverse relationships

**Graph-Only Limitations**:
- Requires exact keyword matches
- Misses semantic similarity
- Limited by reference extraction quality

**Hybrid Benefits**:
- Best of both worlds
- Semantic understanding + structural knowledge
- More comprehensive context

### Why Local LLM?

**Privacy**: Legislation may contain sensitive information  
**Cost**: No API fees for high-volume usage  
**Control**: Full control over model behavior  
**Latency**: No network dependency  

### Why Neo4j + Qdrant?

**Neo4j**:
- Native graph traversal
- Cypher query language
- Excellent for relationships

**Qdrant**:
- Fast vector search
- Rust-based (performant)
- Easy metadata filtering

## Future Architecture Enhancements

1. **Caching Layer**: Redis for frequent queries
2. **API Gateway**: FastAPI with rate limiting
3. **Monitoring**: Prometheus + Grafana
4. **Version Control**: Track legislation changes over time
5. **Multi-modal**: Add support for images/tables in PDFs
6. **Federated Search**: Query multiple legislation databases
