#!/usr/bin/env python3
"""
Document Indexing Script

Processes PDF legislation documents and indexes them into
the GraphRAG system (vector store + knowledge graph).
"""

import sys
from pathlib import Path
import logging
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from processing.pdf_processor import PDFProcessor
from processing.text_chunker import TextChunker
from processing.reference_extractor import ReferenceExtractor
from vector.vector_store import VectorStore
from vector.embeddings import EmbeddingsGenerator
from graph.embedded_graph import GraphBuilder  # Use embedded version (no server needed)

console = Console()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/config.yaml") -> dict:
    """Load configuration."""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def main():
    """Main indexing pipeline."""
    console.print("\n[bold blue]═══ Mevzuat Belgeleri İndeksleme ═══[/bold blue]\n")
    
    # Load config
    config = load_config()
    
    # Get PDF directory
    pdf_dir = Path(config['processing']['pdf_input_dir'])
    if not pdf_dir.exists():
        console.print(f"[red]PDF dizini bulunamadı: {pdf_dir}[/red]")
        return
        
    pdf_files = list(pdf_dir.glob("*.pdf"))
    console.print(f"[green]✓ {len(pdf_files)} PDF dosyası bulundu[/green]\n")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        
        # Step 1: Convert PDFs to Markdown
        task1 = progress.add_task("[cyan]PDF'ler Markdown'a dönüştürülüyor...", total=len(pdf_files))
        
        pdf_processor = PDFProcessor(output_dir=config['processing']['markdown_output_dir'])
        documents = {}
        
        for pdf_file in pdf_files:
            try:
                markdown, metadata = pdf_processor.process_pdf(pdf_file)
                documents[pdf_file.stem] = (markdown, metadata)
                progress.advance(task1)
            except Exception as e:
                logger.error(f"Error processing {pdf_file.name}: {e}")
                
        console.print(f"[green]✓ {len(documents)} belge işlendi[/green]\n")
        
        # Step 2: Extract references
        task2 = progress.add_task("[cyan]Referanslar çıkarılıyor...", total=len(documents))
        
        ref_extractor = ReferenceExtractor()
        all_references = []
        
        for doc_name, (text, metadata) in documents.items():
            refs = ref_extractor.extract_references(text, doc_name)
            all_references.extend(refs)
            progress.advance(task2)
            
        console.print(f"[green]✓ {len(all_references)} referans bulundu[/green]\n")
        
        # Step 3: Chunk documents
        task3 = progress.add_task("[cyan]Belgeler parçalanıyor...", total=len(documents))
        
        chunker = TextChunker(
            chunk_size=config['processing']['chunk_size'],
            chunk_overlap=config['processing']['chunk_overlap'],
            min_chunk_size=config['processing']['min_chunk_size']
        )
        
        all_chunks = {}
        for doc_name, (text, metadata) in documents.items():
            chunks = chunker.chunk_text(text, metadata)
            all_chunks[doc_name] = chunks
            progress.advance(task3)
            
        total_chunks = sum(len(chunks) for chunks in all_chunks.values())
        console.print(f"[green]✓ {total_chunks} parça oluşturuldu[/green]\n")
        
        # Step 4: Generate embeddings
        task4 = progress.add_task("[cyan]Embedding'ler oluşturuluyor...", total=total_chunks)
        
        emb_config = config['embeddings']
        embeddings_gen = EmbeddingsGenerator(
            model_name=emb_config['model_name'],
            device=emb_config['device'],
            batch_size=emb_config['batch_size']
        )
        
        # Flatten chunks for embedding
        all_chunk_list = []
        for chunks in all_chunks.values():
            all_chunk_list.extend(chunks)
            
        # Generate embeddings in batches
        chunk_texts = [chunk.text for chunk in all_chunk_list]
        embeddings = embeddings_gen.encode_batch(chunk_texts, show_progress=False)
        
        for _ in range(total_chunks):
            progress.advance(task4)
            
        console.print(f"[green]✓ Embedding'ler oluşturuldu[/green]\n")
        
        # Step 5: Index into vector store
        task5 = progress.add_task("[cyan]Vektör veritabanına indeksleniyor...", total=1)
        
        qdrant_config = config['qdrant']
        if 'path' in qdrant_config:
            # Embedded mode
            vector_store = VectorStore(
                path=qdrant_config['path'],
                collection_name=qdrant_config['collection_name'],
                vector_size=embeddings_gen.get_embedding_dimension()
            )
        else:
            # Server mode
            vector_store = VectorStore(
                host=qdrant_config['host'],
                port=qdrant_config['port'],
                collection_name=qdrant_config['collection_name'],
                vector_size=embeddings_gen.get_embedding_dimension()
            )
        
        # Create collection
        vector_store.create_collection(recreate=True)
        
        # Add chunks
        chunk_ids = [chunk.chunk_id for chunk in all_chunk_list]
        metadata_list = [chunk.metadata for chunk in all_chunk_list]
        
        vector_store.add_chunks(
            chunk_ids=chunk_ids,
            embeddings=embeddings,
            texts=chunk_texts,
            metadata_list=metadata_list
        )
        
        progress.advance(task5)
        console.print(f"[green]✓ Vektör veritabanına indekslendi[/green]\n")
        
        # Step 6: Build knowledge graph
        task6 = progress.add_task("[cyan]Bilgi grafiği oluşturuluyor...", total=1)
        
        neo4j_config = config['neo4j']
        if 'path' in neo4j_config:
            # Embedded mode
            with GraphBuilder(
                path=neo4j_config['path'],
                database=neo4j_config.get('database', 'neo4j')
            ) as graph_builder:
                graph_builder.clear_database()
                graph_builder.build_graph_from_documents(
                    documents=documents,
                    chunks_dict=all_chunks,
                    references=all_references
                )
                stats = graph_builder.get_graph_statistics()
        else:
            # Server mode
            with GraphBuilder(
                uri=neo4j_config['uri'],
                user=neo4j_config['user'],
                password=neo4j_config['password'],
                database=neo4j_config.get('database', 'neo4j')
            ) as graph_builder:
                graph_builder.clear_database()
                graph_builder.build_graph_from_documents(
                    documents=documents,
                    chunks_dict=all_chunks,
                    references=all_references
                )
                stats = graph_builder.get_graph_statistics()
            
        progress.advance(task6)
        console.print(f"[green]✓ Bilgi grafiği oluşturuldu[/green]\n")
        
    # Print summary
    console.print("\n[bold green]═══ İndeksleme Tamamlandı ═══[/bold green]\n")
    console.print(f"Belgeler: {len(documents)}")
    console.print(f"Parçalar: {total_chunks}")
    console.print(f"Referanslar: {len(all_references)}")
    console.print(f"Graf İstatistikleri:")
    console.print(f"  - Belgeler: {stats.get('documents', 0)}")
    console.print(f"  - Maddeler: {stats.get('articles', 0)}")
    console.print(f"  - Parçalar: {stats.get('chunks', 0)}")
    console.print(f"  - Çapraz Referanslar: {stats.get('cross_references', 0)}")
    console.print("\n[cyan]Sistem sorgu almaya hazır![/cyan]\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]İndeksleme iptal edildi[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Hata: {e}[/red]")
        logger.exception("Indexing error")
