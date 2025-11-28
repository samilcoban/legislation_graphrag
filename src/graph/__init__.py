"""Graph database package for legislation knowledge graph."""

# Use embedded graph for offline demo (no server required)
from .embedded_graph import GraphBuilder, GraphQuery

__all__ = ['GraphBuilder', 'GraphQuery']
