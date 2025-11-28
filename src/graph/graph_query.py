"""
Graph Query Module for Legislation Knowledge Graph

Provides query templates and utilities for retrieving information
from the Neo4j knowledge graph.
"""

from neo4j import GraphDatabase
from typing import List, Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class GraphQuery:
    """Query the legislation knowledge graph."""
    
    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j"):
        """
        Initialize graph query interface.
        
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
        
    def get_document_references(self, doc_name: str) -> List[Dict]:
        """
        Get all documents referenced by a given document.
        
        Args:
            doc_name: Name of the source document
            
        Returns:
            List of referenced documents with relationship details
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (source:Document {name: $doc_name})-[r:REFERENCES]->(target:Document)
                RETURN target.name as target_doc,
                       target.title as target_title,
                       r.reference_text as ref_text,
                       r.source_location as source_loc,
                       r.target_location as target_loc
                """,
                doc_name=doc_name
            )
            
            return [dict(record) for record in result]
            
    def get_related_chunks(
        self, 
        chunk_id: str, 
        max_depth: int = 2
    ) -> List[Dict]:
        """
        Get chunks related through references (graph expansion).
        
        Args:
            chunk_id: Starting chunk ID
            max_depth: Maximum traversal depth
            
        Returns:
            List of related chunks with their text and metadata
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (start:Chunk {chunk_id: $chunk_id})
                MATCH (start)-[:PART_OF|BELONGS_TO*1..2]->(start_doc:Document)
                MATCH (start_doc)-[:REFERENCES*1..$max_depth]->(related_doc:Document)
                MATCH (related_chunk:Chunk)-[:PART_OF]->(related_doc)
                RETURN DISTINCT related_chunk.chunk_id as chunk_id,
                       related_chunk.text as text,
                       related_chunk.article as article,
                       related_doc.name as doc_name,
                       related_doc.title as doc_title
                LIMIT 10
                """,
                chunk_id=chunk_id,
                max_depth=max_depth
            )
            
            return [dict(record) for record in result]
            
    def get_article_by_number(
        self, 
        doc_name: str, 
        article_number: str
    ) -> Optional[Dict]:
        """
        Get a specific article from a document.
        
        Args:
            doc_name: Document name
            article_number: Article number
            
        Returns:
            Article data or None if not found
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (a:Article {doc_name: $doc_name, number: $article_number})
                MATCH (a)-[:PART_OF]->(d:Document)
                RETURN a.number as number,
                       a.text as text,
                       d.name as doc_name,
                       d.title as doc_title
                """,
                doc_name=doc_name,
                article_number=article_number
            )
            
            record = result.single()
            return dict(record) if record else None
            
    def find_chunks_by_article(
        self, 
        doc_name: str, 
        article_number: str
    ) -> List[Dict]:
        """
        Find all chunks belonging to a specific article.
        
        Args:
            doc_name: Document name
            article_number: Article number
            
        Returns:
            List of chunks in the article
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (a:Article {doc_name: $doc_name, number: $article_number})
                MATCH (c:Chunk)-[:BELONGS_TO]->(a)
                RETURN c.chunk_id as chunk_id,
                       c.text as text,
                       c.article as article
                ORDER BY c.start_char
                """,
                doc_name=doc_name,
                article_number=article_number
            )
            
            return [dict(record) for record in result]
            
    def expand_context_with_graph(
        self, 
        chunk_ids: List[str],
        expansion_depth: int = 1
    ) -> List[Dict]:
        """
        Expand a set of chunks with graph-connected chunks.
        
        Args:
            chunk_ids: Initial chunk IDs from vector search
            expansion_depth: How many hops to traverse
            
        Returns:
            Expanded list of chunks with relevance scores
        """
        if not chunk_ids:
            return []
            
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                UNWIND $chunk_ids as start_id
                MATCH (start:Chunk {chunk_id: start_id})
                
                // Get same article chunks
                OPTIONAL MATCH (start)-[:BELONGS_TO]->(a:Article)<-[:BELONGS_TO]-(same_article:Chunk)
                
                // Get referenced document chunks
                OPTIONAL MATCH (start)-[:PART_OF]->(:Document)-[:REFERENCES]->(ref_doc:Document)<-[:PART_OF]-(ref_chunk:Chunk)
                
                WITH start, 
                     collect(DISTINCT same_article) as article_chunks,
                     collect(DISTINCT ref_chunk) as reference_chunks
                
                UNWIND (article_chunks + reference_chunks) as expanded_chunk
                WHERE expanded_chunk IS NOT NULL
                
                RETURN DISTINCT expanded_chunk.chunk_id as chunk_id,
                       expanded_chunk.text as text,
                       expanded_chunk.article as article,
                       CASE 
                         WHEN expanded_chunk IN article_chunks THEN 'same_article'
                         ELSE 'referenced_doc'
                       END as relation_type
                """,
                chunk_ids=chunk_ids
            )
            
            return [dict(record) for record in result]
            
    def get_document_hierarchy(self, doc_name: str) -> Dict:
        """
        Get the full hierarchical structure of a document.
        
        Args:
            doc_name: Document name
            
        Returns:
            Hierarchical structure with articles and chunks
        """
        with self.driver.session(database=self.database) as session:
            # Get document info
            doc_result = session.run(
                """
                MATCH (d:Document {name: $doc_name})
                RETURN d.name as name, d.title as title
                """,
                doc_name=doc_name
            )
            
            doc_record = doc_result.single()
            if not doc_record:
                return {}
                
            doc_info = dict(doc_record)
            
            # Get articles
            articles_result = session.run(
                """
                MATCH (a:Article)-[:PART_OF]->(d:Document {name: $doc_name})
                RETURN a.number as number, a.text as text
                ORDER BY toInteger(a.number)
                """,
                doc_name=doc_name
            )
            
            articles = [dict(record) for record in articles_result]
            
            # Get chunks for each article
            for article in articles:
                chunks = self.find_chunks_by_article(doc_name, article["number"])
                article["chunks"] = chunks
                
            doc_info["articles"] = articles
            return doc_info


if __name__ == "__main__":
    # Test module
    logging.basicConfig(level=logging.INFO)
    print("GraphQuery module loaded successfully")
