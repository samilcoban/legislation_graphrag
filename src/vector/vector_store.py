"""
Vector Store for Turkish Legislation Documents

Manages Qdrant vector database for semantic search over legislation chunks.
"""

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue
)
from typing import List, Dict, Optional, Tuple
import logging
import uuid

logger = logging.getLogger(__name__)


class VectorStore:
    """Manage vector database for legislation chunks."""
    
    def __init__(
        self,
        path: str = None,
        host: str = "localhost",
        port: int = 6333,
        collection_name: str = "legislation_chunks",
        vector_size: int = 1024,
        distance: str = "Cosine"
    ):
        """
        Initialize vector store.
        
        Args:
            path: Local storage path (for embedded mode, no server needed)
            host: Qdrant host (if using server mode)
            port: Qdrant port (if using server mode)
            collection_name: Name of the collection
            vector_size: Dimension of embedding vectors
            distance: Distance metric (Cosine, Euclid, Dot)
        """
        # Use local storage if path provided, otherwise connect to server
        if path:
            from pathlib import Path
            storage_path = Path(path)
            storage_path.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(storage_path))
            logger.info(f"Using local Qdrant storage: {storage_path}")
        else:
            self.client = QdrantClient(host=host, port=port)
            logger.info(f"Connected to Qdrant server: {host}:{port}")
            
        self.collection_name = collection_name
        self.vector_size = vector_size
        
        # Map distance string to enum
        distance_map = {
            "Cosine": Distance.COSINE,
            "Euclid": Distance.EUCLID,
            "Dot": Distance.DOT
        }
        self.distance = distance_map.get(distance, Distance.COSINE)
        
    def create_collection(self, recreate: bool = False):
        """
        Create collection if it doesn't exist.
        
        Args:
            recreate: If True, delete existing collection and recreate
        """
        if recreate and self.client.collection_exists(self.collection_name):
            self.client.delete_collection(self.collection_name)
            logger.info(f"Deleted existing collection: {self.collection_name}")
            
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=self.distance
                )
            )
            logger.info(f"Created collection: {self.collection_name}")
        else:
            logger.info(f"Collection already exists: {self.collection_name}")
            
    def add_chunks(
        self,
        chunk_ids: List[str],
        embeddings: List[List[float]],
        texts: List[str],
        metadata_list: List[Dict[str, str]]
    ):
        """
        Add chunks with embeddings to the vector store.
        
        Args:
            chunk_ids: List of chunk IDs
            embeddings: List of embedding vectors
            texts: List of chunk texts
            metadata_list: List of metadata dictionaries
        """
        if not (len(chunk_ids) == len(embeddings) == len(texts) == len(metadata_list)):
            raise ValueError("All input lists must have the same length")
            
        points = []
        for chunk_id, embedding, text, metadata in zip(
            chunk_ids, embeddings, texts, metadata_list
        ):
            # Combine text and metadata for payload
            payload = {
                "chunk_id": chunk_id,
                "text": text,
                **metadata  # Add all metadata fields
            }
            
            point = PointStruct(
                id=str(uuid.uuid4()),  # Generate unique ID for Qdrant
                vector=embedding,
                payload=payload
            )
            points.append(point)
            
        # Upload in batches
        batch_size = 100
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            self.client.upsert(
                collection_name=self.collection_name,
                points=batch
            )
            
        logger.info(f"Added {len(points)} chunks to vector store")
        
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 20,
        filters: Optional[Dict[str, str]] = None,
        min_score: float = 0.0
    ) -> List[Dict]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filters: Optional metadata filters (e.g., {"filename": "gumruk_kanunu"})
            min_score: Minimum similarity score
            
        Returns:
            List of search results with text, metadata, and scores
        """
        # Build filter if provided
        query_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(
                    FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    )
                )
            if conditions:
                query_filter = Filter(must=conditions)
                
        # Perform search using query_points
        from qdrant_client.models import QueryRequest, VectorParams as QVectorParams
        
        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            limit=top_k,
            query_filter=query_filter,
            score_threshold=min_score
        ).points
        
        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                "chunk_id": result.payload["chunk_id"],
                "text": result.payload["text"],
                "metadata": {
                    k: v for k, v in result.payload.items()
                    if k not in ["chunk_id", "text"]
                },
                "score": result.score
            })
            
        logger.debug(f"Found {len(formatted_results)} results")
        return formatted_results
        
    def get_by_chunk_id(self, chunk_id: str) -> Optional[Dict]:
        """
        Retrieve a specific chunk by its ID.
        
        Args:
            chunk_id: Chunk ID to retrieve
            
        Returns:
            Chunk data or None if not found
        """
        results = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="chunk_id",
                        match=MatchValue(value=chunk_id)
                    )
                ]
            ),
            limit=1
        )
        
        if results[0]:  # results is a tuple (points, next_offset)
            point = results[0][0]
            return {
                "chunk_id": point.payload["chunk_id"],
                "text": point.payload["text"],
                "metadata": {
                    k: v for k, v in point.payload.items()
                    if k not in ["chunk_id", "text"]
                }
            }
        return None
        
    def get_collection_info(self) -> Dict:
        """
        Get information about the collection.
        
        Returns:
            Collection statistics
        """
        info = self.client.get_collection(self.collection_name)
        return {
            "name": self.collection_name,
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "status": info.status
        }
        
    def delete_collection(self):
        """Delete the collection."""
        self.client.delete_collection(self.collection_name)
        logger.info(f"Deleted collection: {self.collection_name}")


if __name__ == "__main__":
    # Test the vector store
    logging.basicConfig(level=logging.INFO)
    print("VectorStore module loaded successfully")
