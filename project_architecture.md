# Mevzuat Project Architecture & Techniques Summary

## 1. System Overview
This project is a **Local GraphRAG (Graph-based Retrieval Augmented Generation)** system designed for questioning and answering Turkish legislation documents. It operates entirely offline on consumer hardware (e.g., laptops with limited VRAM) by utilizing embedded databases and quantized LLMs.

## 2. Core Components

### Databases (Embedded/Local)
- **Vector Database**: `Qdrant` (Local mode)
  - Stores semantic embeddings of text chunks.
  - **Collection**: `legislation_chunks`
  - **Metric**: Cosine Similarity
- **Graph Database**: `Neo4j` (Embedded mode via file storage)
  - Stores the structural relationships and cross-references between laws.
  - **Driver**: `neo4j` Python driver connecting to local bolt port or file path.

### Models
- **LLM**: `Turkish-Llama-8b-v0.1.Q4_K_M.gguf`
  - **Type**: Quantized GGUF model (4-bit quantization).
  - **Inference Engine**: `llama-cpp-python`.
  - **Hardware Strategy**: Hybrid CPU/GPU offloading (e.g., 15 layers on GPU, rest on CPU) to fit within 4GB VRAM.
- **Embeddings**: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
  - **Dimension**: 384
  - **Device**: CPU (to save VRAM for the LLM).

## 3. Key Techniques

### A. Graph Schema & Construction
The knowledge graph represents the hierarchical and inter-connected nature of legal documents.

**Nodes:**
1.  **Document**: Represents a full law or regulation (e.g., "5237 sayılı Kanun").
    *   *Properties*: `name`, `title`, `author`, `creation_date`.
2.  **Article**: Represents a specific article within a document.
    *   *Properties*: `number`, `text`.
3.  **Chunk**: Represents a text segment used for vector search (approx. 512 tokens).
    *   *Properties*: `text`, `chunk_id`, `start_char`, `end_char`.

**Relationships:**
1.  **Hierarchical**:
    *   `(Chunk)-[:PART_OF]->(Document)`
    *   `(Article)-[:PART_OF]->(Document)`
    *   `(Chunk)-[:BELONGS_TO]->(Article)`
2.  **Cross-Reference**:
    *   `(Document)-[:REFERENCES]->(Document)`: Indicates one law citing another.
    *   `(Document)-[:REFERENCES_ARTICLE]->(Article)`: Indicates a specific citation to an article in another law.

### B. Reference Extraction
The system uses **Regex-based Information Extraction** to identify relationships during indexing.
*   **Patterns**: Custom regex for Turkish legal citations (e.g., `(\d+)\s+sayılı\s+Kanun`, `Madde\s+(\d+)`).
*   **Resolution**: Resolves relative references (e.g., "this article") and absolute references to other laws.

### C. Hybrid Retrieval (GraphRAG)
The retrieval strategy combines semantic similarity with graph traversal to find context that vector search alone might miss.

**Algorithm:**
1.  **Vector Search (Stage 1)**:
    *   Query is embedded.
    *   Top-K chunks are retrieved from Qdrant based on cosine similarity.
2.  **Graph Expansion (Stage 2)**:
    *   For each retrieved chunk, the system queries Neo4j to find related nodes.
    *   **Expansion Logic**:
        *   **Same Article**: Retrieves other chunks from the *same article* to provide full context.
        *   **Referenced Documents**: Traverses `[:REFERENCES]` relationships to find chunks in *cited laws*.
3.  **Reranking (Stage 3)**:
    *   Results are scored based on a weighted formula:
        *   `Score = (w1 * VectorScore) + (w2 * GraphScore)`
    *   **Boosting**: Chunks found by *both* methods receive a score boost (e.g., 1.2x multiplier).

## 4. Document Processing Pipeline
1.  **Ingestion**: Reads PDF files from `texts/` directory.
2.  **Chunking**: Splits text into 512-token chunks with 128-token overlap.
3.  **Entity Extraction**: Identifies references to build graph edges.
4.  **Indexing**:
    *   Embeddings -> Qdrant
    *   Nodes/Edges -> Neo4j

## 5. Hardware Optimization Techniques
*   **Quantization**: Uses 4-bit GGUF format to reduce memory usage of the 8B parameter model from ~16GB to ~5GB.
*   **Layer Offloading**: Splits the model between GPU and CPU (`n_gpu_layers`) to maximize performance on limited VRAM.
*   **Embedded Databases**: Avoids the overhead of running full Docker containers for databases, reducing system resource contention.
