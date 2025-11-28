"""
Embedded Graph Store using NetworkX

Lightweight graph database replacement for offline demos.
No server required - uses local file storage.
"""

import networkx as nx
import pickle
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class EmbeddedGraphStore:
    """Embedded graph database using NetworkX."""
    
    def __init__(self, storage_path: str = "data/neo4j_storage"):
        """
        Initialize embedded graph store.
        
        Args:
            storage_path: Path to store graph data
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.graph_file = self.storage_path / "graph.pkl"
        
        # Load or create graph
        if self.graph_file.exists():
            with open(self.graph_file, 'rb') as f:
                self.graph = pickle.load(f)
            logger.info(f"Loaded graph with {self.graph.number_of_nodes()} nodes")
        else:
            self.graph = nx.MultiDiGraph()
            logger.info("Created new graph")
            
    def save(self):
        """Save graph to disk."""
        with open(self.graph_file, 'wb') as f:
            pickle.dump(self.graph, f)
        logger.debug(f"Saved graph to {self.graph_file}")
        
    def close(self):
        """Save and close."""
        self.save()
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def clear_database(self):
        """Clear all data."""
        self.graph.clear()
        self.save()
        logger.info("Cleared graph database")
        
    def add_node(self, node_id: str, node_type: str, **properties):
        """Add a node with properties."""
        self.graph.add_node(node_id, type=node_type, **properties)
        
    def add_edge(self, source: str, target: str, edge_type: str, **properties):
        """Add an edge with properties."""
        self.graph.add_edge(source, target, type=edge_type, **properties)
        
    def get_node(self, node_id: str) -> Optional[Dict]:
        """Get node properties."""
        if node_id in self.graph:
            return dict(self.graph.nodes[node_id])
        return None
        
    def find_nodes(self, node_type: str, **filters) -> List[Dict]:
        """Find nodes by type and filters."""
        results = []
        for node_id, data in self.graph.nodes(data=True):
            if data.get('type') == node_type:
                # Check filters
                match = all(data.get(k) == v for k, v in filters.items())
                if match:
                    results.append({'id': node_id, **data})
        return results
        
    def get_neighbors(self, node_id: str, edge_type: Optional[str] = None) -> List[Dict]:
        """Get neighboring nodes."""
        neighbors = []
        if node_id in self.graph:
            for neighbor in self.graph.successors(node_id):
                # Get edge data
                edges = self.graph.get_edge_data(node_id, neighbor)
                for edge_data in edges.values():
                    if edge_type is None or edge_data.get('type') == edge_type:
                        node_data = dict(self.graph.nodes[neighbor])
                        neighbors.append({'id': neighbor, **node_data})
        return neighbors
        
    def get_statistics(self) -> Dict:
        """Get graph statistics."""
        stats = {
            'nodes': self.graph.number_of_nodes(),
            'edges': self.graph.number_of_edges(),
        }
        
        # Count by node type
        node_types = {}
        for _, data in self.graph.nodes(data=True):
            ntype = data.get('type', 'unknown')
            node_types[ntype] = node_types.get(ntype, 0) + 1
        stats['node_types'] = node_types
        
        return stats


# Adapter to match Neo4j interface
class GraphBuilder:
    """Graph builder using embedded storage."""
    
    def __init__(self, path: str, **kwargs):
        self.store = EmbeddedGraphStore(path)
        self.database = kwargs.get('database', 'mevzuat')
        
    def close(self):
        self.store.close()
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def clear_database(self):
        self.store.clear_database()
        
    def create_indexes(self):
        # No-op for embedded version
        pass
        
    def create_document_node(self, doc_name: str, metadata: Dict) -> str:
        node_id = f"doc:{doc_name}"
        self.store.add_node(node_id, 'Document', name=doc_name, **metadata)
        return node_id
        
    def create_chunk_nodes(self, chunks, doc_name: str):
        for chunk in chunks:
            self.create_single_chunk_node(chunk.chunk_id, doc_name, chunk.text, chunk.metadata)
        self.store.save()

    def create_single_chunk_node(self, chunk_id: str, doc_name: str, text: str, metadata: Dict = None):
        node_id = f"chunk:{chunk_id}"
        self.store.add_node(
            node_id, 'Chunk',
            chunk_id=chunk_id,
            text=text,
            **(metadata or {})
        )
        # Link to document
        self.store.add_edge(node_id, f"doc:{doc_name}", 'PART_OF')
        
    def create_article_nodes(self, chunks, doc_name: str):
        articles = {}
        for chunk in chunks:
            article_num = chunk.metadata.get('article_number')
            if article_num and article_num not in articles:
                articles[article_num] = chunk.metadata.get('article', '')
                
        for article_num, article_text in articles.items():
            node_id = f"article:{doc_name}:{article_num}"
            self.store.add_node(
                node_id, 'Article',
                doc_name=doc_name,
                number=article_num,
                text=article_text
            )
            self.store.add_edge(node_id, f"doc:{doc_name}", 'PART_OF')
            
        self.store.save()
        
    def create_reference_relationships(self, references):
        for ref in references:
            source_id = f"doc:{ref.source_doc}"
            target_id = f"doc:{ref.target_doc}"
            self.store.add_edge(
                source_id, target_id, 'REFERENCES',
                reference_text=ref.reference_text,
                ref_type=ref.reference_type
            )
        self.store.save()
        
    def build_graph_from_documents(self, documents, chunks_dict, references):
        logger.info("Building embedded graph...")
        self.create_indexes()
        
        for doc_name, (text, metadata) in documents.items():
            self.create_document_node(doc_name, metadata)
            
        for doc_name, chunks in chunks_dict.items():
            self.create_chunk_nodes(chunks, doc_name)
            self.create_article_nodes(chunks, doc_name)
            
        self.create_reference_relationships(references)
        logger.info("Graph construction complete")
        
    def get_graph_statistics(self) -> Dict:
        stats = self.store.get_statistics()
        return {
            'documents': stats['node_types'].get('Document', 0),
            'articles': stats['node_types'].get('Article', 0),
            'chunks': stats['node_types'].get('Chunk', 0),
            'cross_references': stats['edges'],
        }


class GraphQuery:
    """Graph query using embedded storage."""
    
    def __init__(self, path: str, **kwargs):
        self.store = EmbeddedGraphStore(path)
        self.database = kwargs.get('database', 'mevzuat')
        
    def close(self):
        self.store.close()
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def expand_context_with_graph(self, chunk_ids: List[str], expansion_depth: int = 1) -> List[Dict]:
        """Expand context using graph traversal."""
        expanded = []
        
        for chunk_id in chunk_ids:
            node_id = f"chunk:{chunk_id}"
            
            # Get neighbors
            neighbors = self.store.get_neighbors(node_id)
            for neighbor in neighbors:
                if neighbor.get('type') == 'Chunk':
                    expanded.append({
                        'chunk_id': neighbor.get('chunk_id', ''),
                        'text': neighbor.get('text', ''),
                        'article': neighbor.get('article', ''),
                        'relation_type': 'graph_neighbor'
                    })
                    
        return expanded
        
    def get_graph_statistics(self) -> Dict:
        return self.store.get_statistics()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Embedded graph store loaded successfully")
