#!/usr/bin/env python3
"""
Fast Indexing Script - Skip Markdown Creation

This script assumes markdowns already exist and skips PDF conversion.
It goes directly to: Reference extraction → Chunking → Embeddings → Graph → Vector DB
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import yaml
import logging
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from tqdm import tqdm

from processing.text_chunker import TextChunker
from processing.reference_extractor import ReferenceExtractor
from vector.vector_store import VectorStore
from vector.embeddings import EmbeddingsGenerator
from graph.embedded_graph import GraphBuilder

console = Console()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    # Load config
    with open("config/config.yaml") as f:
        config = yaml.safe_load(f)
    
    console.print("\n[bold cyan]═══ Fast Indexing (Skip Markdown Creation) ═══[/bold cyan]\n")
    
    # Find existing markdown files
    markdown_dir = Path("data/markdown")
    markdown_files = list(markdown_dir.glob("*.md"))
    
    console.print(f"✓ Found {len(markdown_files)} markdown files\n")
    
    if len(markdown_files) == 0:
        console.print("[red]❌ No markdown files found! Run full indexing first.[/red]")
        return
    
    # Initialize components
    console.print("Initializing components...")
    ref_extractor = ReferenceExtractor()
    chunker = TextChunker(
        chunk_size=config['processing']['chunk_size'],
        chunk_overlap=config['processing']['chunk_overlap']
    )
    
    embeddings_gen = EmbeddingsGenerator(
        model_name=config['embeddings']['model_name'],
        device=config['embeddings']['device'],
        batch_size=config['embeddings']['batch_size']
    )
    
    # Process documents
    all_chunks = []
    all_references = []
    doc_metadata = {}
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        
        # Step 1: Extract references and chunk
        task1 = progress.add_task("Extracting references...", total=len(markdown_files))
        task2 = progress.add_task("Chunking documents...", total=len(markdown_files))
        
        for md_file in markdown_files:
            doc_id = md_file.stem
            text = md_file.read_text(encoding='utf-8')
            
            # Extract references
            refs = ref_extractor.extract_references(text, doc_id)
            all_references.extend(refs)
            progress.advance(task1)
            
            # Chunk text
            chunks = chunker.chunk_text(text, {"doc_id": doc_id})
            all_chunks.extend(chunks)
            doc_metadata[doc_id] = {"title": doc_id, "filename": md_file.name}
            progress.advance(task2)
        
        console.print(f"\n✓ {len(all_chunks)} chunks created")
        console.print(f"✓ {len(all_references)} references extracted\n")
        
        # Step 2: Generate embeddings
        task3 = progress.add_task("Generating embeddings...", total=1)
        
        chunk_texts = [chunk.text for chunk in all_chunks]
        chunk_ids = [chunk.chunk_id for chunk in all_chunks]
        
        embeddings = embeddings_gen.encode_batch(chunk_texts, show_progress=True)
        progress.advance(task3)
        
        console.print(f"✓ Embeddings generated\n")
        
        # Step 3: Index to vector store
        task4 = progress.add_task("Indexing to vector database...", total=1)
        
        vector_store = VectorStore(
            path=config['qdrant']['path'],
            collection_name=config['qdrant']['collection_name'],
            vector_size=embeddings_gen.get_embedding_dimension()
        )
        
        vector_store.create_collection(recreate=True)
        
        metadata_list = [
            {
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.metadata.get('doc_id', ''),
                "title": doc_metadata.get(chunk.metadata.get('doc_id', ''), {}).get('title', ''),
                "chunk_index": chunk.metadata.get('chunk_index', 0)
            }
            for chunk in all_chunks
        ]
        
        vector_store.add_chunks(
            chunk_ids=chunk_ids,
            embeddings=embeddings,
            texts=chunk_texts,
            metadata_list=metadata_list
        )
        
        progress.advance(task4)
        console.print(f"✓ Indexed {len(chunk_ids)} chunks\n")
        
        # Step 4: Build graph
        task5 = progress.add_task("Building knowledge graph...", total=1)
        
        with GraphBuilder(path=config['neo4j']['path']) as graph_builder:
            graph_builder.clear_database()
            
            # Add documents
            for doc_id, metadata in doc_metadata.items():
                graph_builder.create_document_node(doc_id, metadata)
            
            # Add chunks
            for chunk in all_chunks:
                graph_builder.create_single_chunk_node(
                    chunk.chunk_id,
                    chunk.metadata.get('doc_id', ''),
                    chunk.text,
                    chunk.metadata
                )
            
            # Add references
            graph_builder.create_reference_relationships(all_references)
            
            stats = graph_builder.get_graph_statistics()
        
        progress.advance(task5)
        console.print(f"✓ Graph built: {stats}\n")
    
    console.print("[bold green]✅ Indexing Complete![/bold green]\n")
    console.print(f"📊 Summary:")
    console.print(f"  - Documents: {len(markdown_files)}")
    console.print(f"  - Chunks: {len(all_chunks)}")
    console.print(f"  - References: {len(all_references)}")
    console.print(f"  - Embeddings: {len(embeddings)}")
    console.print()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  Indexing interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        logger.error("Indexing error", exc_info=True)
        console.print(f"\n[red]❌ Error: {e}[/red]")
        sys.exit(1)
