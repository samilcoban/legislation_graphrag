"""
Hybrid Retriever for GraphRAG

Combines vector search and graph traversal for comprehensive
context retrieval from legislation documents.
"""

from typing import List, Dict, Optional, Tuple
import logging
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))
from vector.vector_store import VectorStore
from vector.embeddings import EmbeddingsGenerator
from graph.graph_query import GraphQuery

logger = logging.getLogger(__name__)


class HybridRetriever:
    """Hybrid retrieval combining vector search and graph expansion."""
    
    def __init__(
        self,
        vector_store: VectorStore,
        embeddings_generator: EmbeddingsGenerator,
        graph_query: GraphQuery,
        vector_top_k: int = 20,
        graph_expansion_depth: int = 2,
        final_top_k: int = 5,
        min_similarity_score: float = 0.5,
        rerank: bool = True
    ):
        """
        Initialize hybrid retriever.
        
        Args:
            vector_store: Vector database instance
            embeddings_generator: Embeddings generator instance
            graph_query: Graph query instance
            vector_top_k: Number of results from vector search
            graph_expansion_depth: Depth for graph traversal
            final_top_k: Final number of results to return
            min_similarity_score: Minimum similarity threshold
            rerank: Whether to rerank results
        """
        self.vector_store = vector_store
        self.embeddings = embeddings_generator
        self.graph = graph_query
        self.vector_top_k = vector_top_k
        self.graph_expansion_depth = graph_expansion_depth
        self.final_top_k = final_top_k
        self.min_similarity_score = min_similarity_score
        self.rerank = rerank
        
    def retrieve(
        self,
        query: str,
        filters: Optional[Dict[str, str]] = None,
        strategy: str = "hybrid"
    ) -> List[Dict]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Search query
            filters: Optional metadata filters
            strategy: Retrieval strategy ("vector", "graph", "hybrid")
            
        Returns:
            List of retrieved chunks with scores and metadata
        """
        logger.info(f"Retrieving with strategy: {strategy}")
        
        if strategy == "vector":
            return self._vector_only_retrieval(query, filters)
        elif strategy == "graph":
            return self._graph_only_retrieval(query, filters)
        else:  # hybrid
            return self._hybrid_retrieval(query, filters)
            
    def _vector_only_retrieval(
        self,
        query: str,
        filters: Optional[Dict[str, str]] = None
    ) -> List[Dict]:
        """Vector search only."""
        # Encode query
        query_embedding = self.embeddings.encode_query(query)
        
        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.final_top_k,
            filters=filters,
            min_score=self.min_similarity_score
        )
        
        logger.info(f"Vector search returned {len(results)} results")
        return results
        
    def _graph_only_retrieval(
        self,
        query: str,
        filters: Optional[Dict[str, str]] = None
    ) -> List[Dict]:
        """
        Graph-based retrieval (start with vector, then expand via graph).
        """
        # Get initial chunks via vector search
        query_embedding = self.embeddings.encode_query(query)
        initial_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=5,  # Fewer initial results for graph expansion
            filters=filters,
            min_score=self.min_similarity_score
        )
        
        if not initial_results:
            return []
            
        # Extract chunk IDs
        chunk_ids = [r["chunk_id"] for r in initial_results]
        
        # Expand via graph
        expanded_chunks = self.graph.expand_context_with_graph(
            chunk_ids=chunk_ids,
            expansion_depth=self.graph_expansion_depth
        )
        
        logger.info(f"Graph expansion returned {len(expanded_chunks)} chunks")
        
        # Format results
        results = []
        for chunk in expanded_chunks:
            results.append({
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "metadata": {"article": chunk.get("article", "")},
                "score": 0.8 if chunk.get("relation_type") == "same_article" else 0.6,
                "source": "graph_expansion"
            })
            
        return results[:self.final_top_k]
        
    def _hybrid_retrieval(
        self,
        query: str,
        filters: Optional[Dict[str, str]] = None
    ) -> List[Dict]:
        """
        Hybrid retrieval: vector search + graph expansion + reranking.
        """
        # Stage 1: Vector search
        query_embedding = self.embeddings.encode_query(query)
        vector_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.vector_top_k,
            filters=filters,
            min_score=self.min_similarity_score
        )
        
        logger.info(f"Stage 1 - Vector search: {len(vector_results)} results")
        
        if not vector_results:
            return []
            
        # Stage 2: Graph expansion
        chunk_ids = [r["chunk_id"] for r in vector_results]
        expanded_chunks = self.graph.expand_context_with_graph(
            chunk_ids=chunk_ids,
            expansion_depth=self.graph_expansion_depth
        )
        
        logger.info(f"Stage 2 - Graph expansion: {len(expanded_chunks)} additional chunks")
        
        # Combine results
        all_chunks = {}
        
        # Add vector results with their scores
        for result in vector_results:
            all_chunks[result["chunk_id"]] = {
                **result,
                "vector_score": result["score"],
                "graph_score": 0.0,
                "source": "vector"
            }
            
        # Add graph-expanded chunks
        for chunk in expanded_chunks:
            chunk_id = chunk["chunk_id"]
            if chunk_id not in all_chunks:
                # New chunk from graph expansion
                graph_score = 0.7 if chunk.get("relation_type") == "same_article" else 0.5
                all_chunks[chunk_id] = {
                    "chunk_id": chunk_id,
                    "text": chunk["text"],
                    "metadata": {"article": chunk.get("article", "")},
                    "vector_score": 0.0,
                    "graph_score": graph_score,
                    "source": "graph"
                }
            else:
                # Chunk found in both vector and graph
                all_chunks[chunk_id]["graph_score"] = 0.8
                all_chunks[chunk_id]["source"] = "both"
                
        # Stage 3: Reranking
        if self.rerank:
            ranked_results = self._rerank_results(list(all_chunks.values()))
        else:
            # Simple scoring: combine vector and graph scores
            for chunk in all_chunks.values():
                chunk["score"] = (
                    0.7 * chunk["vector_score"] + 
                    0.3 * chunk["graph_score"]
                )
            ranked_results = sorted(
                all_chunks.values(),
                key=lambda x: x["score"],
                reverse=True
            )
            
        logger.info(f"Stage 3 - Reranking complete")
        
        # Return top-k results
        final_results = ranked_results[:self.final_top_k]
        logger.info(f"Returning {len(final_results)} final results")
        
        return final_results
        
    def _rerank_results(self, results: List[Dict]) -> List[Dict]:
        """
        Rerank results based on multiple signals.
        
        Args:
            results: List of results to rerank
            
        Returns:
            Reranked results
        """
        for result in results:
            # Combine scores with weights
            vector_score = result.get("vector_score", 0.0)
            graph_score = result.get("graph_score", 0.0)
            
            # Boost if found in both vector and graph
            source_boost = 1.2 if result["source"] == "both" else 1.0
            
            # Combined score
            combined_score = (
                0.6 * vector_score +  # Vector search is primary
                0.4 * graph_score     # Graph provides context
            ) * source_boost
            
            result["score"] = min(combined_score, 1.0)  # Cap at 1.0
            
        # Sort by combined score
        return sorted(results, key=lambda x: x["score"], reverse=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("HybridRetriever module loaded successfully")
