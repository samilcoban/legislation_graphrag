"""
Graph Builder for Turkish Legislation Knowledge Graph

Builds a Neo4j knowledge graph from legislation documents with
hierarchical structure and cross-references.
"""

from neo4j import GraphDatabase
from typing import List, Dict, Optional
import logging
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from processing.reference_extractor import Reference
from processing.text_chunker import Chunk

logger = logging.getLogger(__name__)


class GraphBuilder:
    """Build and manage legislation knowledge graph in Neo4j."""
    
    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j"):
        """
        Initialize graph builder.
        
        Args:
            uri: Neo4j connection URI
            user: Database user
            password: Database password
            database: Database name
        """
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.database = database
        
    def close(self):
        """Close database connection."""
        self.driver.close()
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def clear_database(self):
        """Clear all nodes and relationships (use with caution!)."""
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")
            logger.info("Cleared all nodes and relationships")
            
    def create_indexes(self):
        """Create indexes for better query performance."""
        with self.driver.session(database=self.database) as session:
            # Index on document names
            session.run(
                "CREATE INDEX document_name IF NOT EXISTS "
                "FOR (d:Document) ON (d.name)"
            )
            
            # Index on article numbers
            session.run(
                "CREATE INDEX article_number IF NOT EXISTS "
                "FOR (a:Article) ON (a.number)"
            )
            
            # Index on chunk IDs
            session.run(
                "CREATE INDEX chunk_id IF NOT EXISTS "
                "FOR (c:Chunk) ON (c.chunk_id)"
            )
            
            logger.info("Created database indexes")
            
    def create_document_node(
        self, 
        doc_name: str, 
        metadata: Dict[str, str]
    ) -> str:
        """
        Create a document node.
        
        Args:
            doc_name: Document name
            metadata: Document metadata
            
        Returns:
            Document node ID
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MERGE (d:Document {name: $name})
                SET d.title = $title,
                    d.author = $author,
                    d.subject = $subject,
                    d.keywords = $keywords,
                    d.creation_date = $creation_date
                RETURN id(d) as node_id
                """,
                name=doc_name,
                title=metadata.get("title", ""),
                author=metadata.get("author", ""),
                subject=metadata.get("subject", ""),
                keywords=metadata.get("keywords", ""),
                creation_date=metadata.get("creation_date", "")
            )
            
            node_id = result.single()["node_id"]
            logger.debug(f"Created document node: {doc_name}")
            return str(node_id)
            
    def create_chunk_nodes(
        self, 
        chunks: List[Chunk], 
        doc_name: str
    ):
        """
        Create chunk nodes and link to document.
        
        Args:
            chunks: List of text chunks
            doc_name: Parent document name
        """
        with self.driver.session(database=self.database) as session:
            for chunk in chunks:
                session.run(
                    """
                    MATCH (d:Document {name: $doc_name})
                    MERGE (c:Chunk {chunk_id: $chunk_id})
                    SET c.text = $text,
                        c.article = $article,
                        c.article_number = $article_number,
                        c.section = $section,
                        c.start_char = $start_char,
                        c.end_char = $end_char
                    MERGE (c)-[:PART_OF]->(d)
                    """,
                    doc_name=doc_name,
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    article=chunk.metadata.get("article", ""),
                    article_number=chunk.metadata.get("article_number", ""),
                    section=chunk.metadata.get("section", ""),
                    start_char=chunk.start_char,
                    end_char=chunk.end_char
                )
                
        logger.info(f"Created {len(chunks)} chunk nodes for {doc_name}")
        
    def create_article_nodes(
        self, 
        chunks: List[Chunk], 
        doc_name: str
    ):
        """
        Create article nodes from chunks and establish hierarchy.
        
        Args:
            chunks: List of text chunks
            doc_name: Parent document name
        """
        # Extract unique articles
        articles = {}
        for chunk in chunks:
            article_num = chunk.metadata.get("article_number")
            article_text = chunk.metadata.get("article")
            
            if article_num and article_num not in articles:
                articles[article_num] = article_text
                
        with self.driver.session(database=self.database) as session:
            for article_num, article_text in articles.items():
                session.run(
                    """
                    MATCH (d:Document {name: $doc_name})
                    MERGE (a:Article {doc_name: $doc_name, number: $number})
                    SET a.text = $text
                    MERGE (a)-[:PART_OF]->(d)
                    """,
                    doc_name=doc_name,
                    number=article_num,
                    text=article_text
                )
                
                # Link chunks to articles
                session.run(
                    """
                    MATCH (a:Article {doc_name: $doc_name, number: $number})
                    MATCH (c:Chunk)-[:PART_OF]->(:Document {name: $doc_name})
                    WHERE c.article_number = $number
                    MERGE (c)-[:BELONGS_TO]->(a)
                    """,
                    doc_name=doc_name,
                    number=article_num
                )
                
        logger.info(f"Created {len(articles)} article nodes for {doc_name}")
        
    def create_reference_relationships(
        self, 
        references: List[Reference]
    ):
        """
        Create reference relationships between documents and articles.
        
        Args:
            references: List of extracted references
        """
        with self.driver.session(database=self.database) as session:
            for ref in references:
                # Create relationship based on reference type
                if ref.reference_type == "LAW":
                    # Cross-document reference
                    session.run(
                        """
                        MATCH (source:Document {name: $source_doc})
                        MERGE (target:Document {name: $target_doc})
                        MERGE (source)-[r:REFERENCES]->(target)
                        SET r.reference_text = $ref_text,
                            r.source_location = $source_loc,
                            r.target_location = $target_loc,
                            r.type = $ref_type
                        """,
                        source_doc=ref.source_doc,
                        target_doc=ref.target_doc,
                        ref_text=ref.reference_text,
                        source_loc=ref.source_location,
                        target_loc=ref.target_location,
                        ref_type=ref.reference_type
                    )
                    
                elif ref.reference_type == "ARTICLE":
                    # Internal article reference
                    session.run(
                        """
                        MATCH (source_doc:Document {name: $source_doc})
                        MATCH (target_article:Article {doc_name: $source_doc})
                        WHERE target_article.text CONTAINS $target_loc
                        MERGE (source_doc)-[r:REFERENCES_ARTICLE]->(target_article)
                        SET r.reference_text = $ref_text,
                            r.source_location = $source_loc
                        """,
                        source_doc=ref.source_doc,
                        target_loc=ref.target_location,
                        ref_text=ref.reference_text,
                        source_loc=ref.source_location
                    )
                    
        logger.info(f"Created {len(references)} reference relationships")
        
    def build_graph_from_documents(
        self,
        documents: Dict[str, tuple[str, Dict[str, str]]],
        chunks_dict: Dict[str, List[Chunk]],
        references: List[Reference]
    ):
        """
        Build complete knowledge graph from processed documents.
        
        Args:
            documents: Dict mapping doc names to (text, metadata)
            chunks_dict: Dict mapping doc names to chunk lists
            references: List of all extracted references
        """
        logger.info("Building knowledge graph...")
        
        # Create indexes first
        self.create_indexes()
        
        # Create document nodes
        for doc_name, (text, metadata) in documents.items():
            self.create_document_node(doc_name, metadata)
            
        # Create chunks and articles for each document
        for doc_name, chunks in chunks_dict.items():
            self.create_chunk_nodes(chunks, doc_name)
            self.create_article_nodes(chunks, doc_name)
            
        # Create reference relationships
        self.create_reference_relationships(references)
        
        logger.info("Knowledge graph construction complete")
        
    def get_graph_statistics(self) -> Dict[str, int]:
        """
        Get statistics about the knowledge graph.
        
        Returns:
            Dictionary with node and relationship counts
        """
        with self.driver.session(database=self.database) as session:
            # Count nodes by type
            doc_count = session.run("MATCH (d:Document) RETURN count(d) as count").single()["count"]
            article_count = session.run("MATCH (a:Article) RETURN count(a) as count").single()["count"]
            chunk_count = session.run("MATCH (c:Chunk) RETURN count(c) as count").single()["count"]
            
            # Count relationships
            ref_count = session.run("MATCH ()-[r:REFERENCES]->() RETURN count(r) as count").single()["count"]
            
            return {
                "documents": doc_count,
                "articles": article_count,
                "chunks": chunk_count,
                "cross_references": ref_count,
            }


if __name__ == "__main__":
    # Test the graph builder
    logging.basicConfig(level=logging.INFO)
    
    # This is just a test - actual usage will be in the indexing script
    print("GraphBuilder module loaded successfully")
    print("Use this module via scripts/index_documents.py")
