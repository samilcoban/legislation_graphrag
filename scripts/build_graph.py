#!/usr/bin/env python3
"""
Build Graph Only Script

This script rebuilds the graph database from existing markdowns.
It skips embedding generation and vector indexing.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import yaml
import logging
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from processing.text_chunker import TextChunker
from processing.reference_extractor import ReferenceExtractor
from graph.embedded_graph import GraphBuilder

console = Console()
logging.basicConfig(level=logging.INFO)

def main():
    # Load config
    with open("config/config.yaml") as f:
        config = yaml.safe_load(f)
    
    console.print("\n[bold cyan]═══ Building Knowledge Graph ═══[/bold cyan]\n")
    
    # Find existing markdown files
    markdown_dir = Path("data/markdown")
    markdown_files = list(markdown_dir.glob("*.md"))
    
    console.print(f"✓ Found {len(markdown_files)} markdown files")
    
    # Initialize components
    ref_extractor = ReferenceExtractor()
    chunker = TextChunker(
        chunk_size=config['processing']['chunk_size'],
        chunk_overlap=config['processing']['chunk_overlap']
    )
    
    all_chunks = []
    all_references = []
    doc_metadata = {}
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        
        task1 = progress.add_task("Processing documents...", total=len(markdown_files))
        
        for md_file in markdown_files:
            doc_id = md_file.stem
            text = md_file.read_text(encoding='utf-8')
            
            # Extract references
            refs = ref_extractor.extract_references(text, doc_id)
            all_references.extend(refs)
            
            # Chunk text
            chunks = chunker.chunk_text(text, {"doc_id": doc_id})
            all_chunks.extend(chunks)
            doc_metadata[doc_id] = {"title": doc_id, "filename": md_file.name}
            
            progress.advance(task1)
            
        # Build graph
        task2 = progress.add_task("Building graph...", total=1)
        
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
            
        progress.advance(task2)
        
    console.print(f"\n[bold green]✅ Graph Built Successfully![/bold green]")
    console.print(f"Stats: {stats}\n")

if __name__ == "__main__":
    main()
