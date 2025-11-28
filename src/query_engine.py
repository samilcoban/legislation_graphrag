"""
Query Engine for Turkish Legislation GraphRAG System

Main orchestration layer that coordinates retrieval and generation.
"""

import yaml
from pathlib import Path
from typing import Dict, Optional, Iterator
import logging

from vector.vector_store import VectorStore
from vector.embeddings import EmbeddingsGenerator
from graph.graph_query import GraphQuery
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.context_builder import ContextBuilder
from llm.llm_interface import LLMInterface
from llm.prompt_templates import PromptTemplates

logger = logging.getLogger(__name__)


class QueryEngine:
    """Main query engine for legislation Q&A."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """
        Initialize query engine from config.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self._load_config(config_path)
        self._initialize_components()
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
            
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            
        logger.info(f"Loaded configuration from {config_path}")
        return config
        
    def _initialize_components(self):
        """Initialize all system components."""
        logger.info("Initializing query engine components...")
        
        # Initialize embeddings generator
        emb_config = self.config['embeddings']
        self.embeddings = EmbeddingsGenerator(
            model_name=emb_config['model_name'],
            device=emb_config['device'],
            batch_size=emb_config['batch_size'],
            max_length=emb_config['max_length'],
            normalize=emb_config['normalize_embeddings']
        )
        
        # Initialize vector store
        qdrant_config = self.config['qdrant']
        if 'path' in qdrant_config:
            # Embedded mode (local storage)
            self.vector_store = VectorStore(
                path=qdrant_config['path'],
                collection_name=qdrant_config['collection_name'],
                vector_size=qdrant_config['vector_size'],
                distance=qdrant_config['distance']
            )
        else:
            # Server mode
            self.vector_store = VectorStore(
                host=qdrant_config['host'],
                port=qdrant_config['port'],
                collection_name=qdrant_config['collection_name'],
                vector_size=qdrant_config['vector_size'],
                distance=qdrant_config['distance']
            )
        
        # Initialize graph query
        neo4j_config = self.config['neo4j']
        if 'path' in neo4j_config:
            # Embedded mode (local storage)
            self.graph_query = GraphQuery(
                path=neo4j_config['path'],
                database=neo4j_config.get('database', 'neo4j')
            )
        else:
            # Server mode
            self.graph_query = GraphQuery(
                uri=neo4j_config['uri'],
                user=neo4j_config['user'],
                password=neo4j_config['password'],
                database=neo4j_config.get('database', 'neo4j')
            )
        
        # Initialize hybrid retriever
        retrieval_config = self.config['retrieval']
        self.retriever = HybridRetriever(
            vector_store=self.vector_store,
            embeddings_generator=self.embeddings,
            graph_query=self.graph_query,
            vector_top_k=retrieval_config['vector_top_k'],
            graph_expansion_depth=retrieval_config['graph_expansion_depth'],
            final_top_k=retrieval_config['final_top_k'],
            min_similarity_score=retrieval_config['min_similarity_score'],
            rerank=retrieval_config['rerank']
        )
        
        # Initialize context builder
        llm_config = self.config['llm']
        self.context_builder = ContextBuilder(
            max_tokens=llm_config['n_ctx'] - llm_config['max_tokens'] - 500,  # Leave room for query and response
            include_metadata=True,
            include_citations=True
        )
        
        # Initialize LLM
        self.llm = LLMInterface(
            model_path=llm_config['model_path'],
            n_ctx=llm_config['n_ctx'],
            n_gpu_layers=llm_config['n_gpu_layers'],
            n_threads=llm_config['n_threads'],
            temperature=llm_config['temperature'],
            top_p=llm_config['top_p'],
            max_tokens=llm_config['max_tokens'],
            repeat_penalty=llm_config['repeat_penalty']
        )
        
        # Initialize prompt templates
        self.prompt_templates = PromptTemplates()
        
        logger.info("All components initialized successfully")
        
    def query(
        self,
        question: str,
        strategy: str = "hybrid",
        include_citations: bool = True,
        stream: bool = False
    ) -> Dict:
        """
        Answer a question about legislation.
        
        Args:
            question: User question
            strategy: Retrieval strategy ("vector", "graph", "hybrid")
            include_citations: Include source citations
            stream: Stream response (returns iterator if True)
            
        Returns:
            Dictionary with answer, context, and citations
        """
        logger.info(f"Processing query: {question}")
        
        # Step 1: Retrieve relevant chunks
        retrieved_chunks = self.retriever.retrieve(
            query=question,
            strategy=strategy
        )
        
        if not retrieved_chunks:
            return {
                "answer": "Üzgünüm, bu soruyla ilgili mevzuat bulunamadı.",
                "context": "",
                "citations": [],
                "retrieved_chunks": 0
            }
            
        logger.info(f"Retrieved {len(retrieved_chunks)} chunks")
        
        # Step 2: Build context
        context, citations = self.context_builder.build_context(
            query=question,
            retrieved_chunks=retrieved_chunks
        )
        
        # Step 3: Build prompt
        prompt = self.prompt_templates.build_prompt(
            query=question,
            context=context,
            include_system=True,
            include_examples=False  # Can enable for better quality
        )
        
        # Step 4: Generate answer
        if stream:
            # Return streaming response
            return {
                "answer_stream": self.llm.generate_stream(prompt),
                "context": context,
                "citations": citations if include_citations else [],
                "retrieved_chunks": len(retrieved_chunks)
            }
        else:
            answer = self.llm.generate(prompt)
            
            # Add citations to answer if requested
            if include_citations and citations:
                citation_text = self.context_builder.format_citations(citations)
                answer = answer + citation_text
                
            return {
                "answer": answer,
                "context": context,
                "citations": citations if include_citations else [],
                "retrieved_chunks": len(retrieved_chunks)
            }
            
    def query_stream(self, question: str, strategy: str = "hybrid") -> Iterator[str]:
        """
        Stream answer to a question.
        
        Args:
            question: User question
            strategy: Retrieval strategy
            
        Yields:
            Answer tokens
        """
        result = self.query(question, strategy=strategy, stream=True)
        
        for token in result["answer_stream"]:
            yield token
            
    def get_system_status(self) -> Dict:
        """
        Get system status and statistics.
        
        Returns:
            Dictionary with system information
        """
        try:
            vector_info = self.vector_store.get_collection_info()
            graph_stats = self.graph_query.get_graph_statistics() if hasattr(self.graph_query, 'get_graph_statistics') else {}
            llm_info = self.llm.get_model_info()
            
            return {
                "status": "operational",
                "vector_store": vector_info,
                "graph_database": graph_stats,
                "llm": llm_info
            }
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
            
    def close(self):
        """Close all connections."""
        self.graph_query.close()
        logger.info("Query engine closed")
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("QueryEngine module loaded successfully")
    print("\nTo use the query engine:")
    print("1. Ensure databases are running (Neo4j, Qdrant)")
    print("2. Ensure documents are indexed")
    print("3. Ensure LLM model is downloaded")
    print("4. Run: python src/cli.py")
