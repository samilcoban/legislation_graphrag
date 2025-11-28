"""
Embeddings Generator for Turkish Legislation

Generates embeddings for text chunks using multilingual models
optimized for Turkish language.
"""

from sentence_transformers import SentenceTransformer
from typing import List, Union
import torch
import logging

logger = logging.getLogger(__name__)


class EmbeddingsGenerator:
    """Generate embeddings for Turkish text."""
    
    def __init__(
        self,
        model_name: str = "intfloat/multilingual-e5-large",
        device: str = "cuda",
        batch_size: int = 32,
        max_length: int = 512,
        normalize: bool = True
    ):
        """
        Initialize embeddings generator.
        
        Args:
            model_name: HuggingFace model name
            device: Device to use (cuda/cpu)
            batch_size: Batch size for encoding
            max_length: Maximum sequence length
            normalize: Whether to normalize embeddings
        """
        self.model_name = model_name
        self.batch_size = batch_size
        self.max_length = max_length
        self.normalize = normalize
        
        # Check if CUDA is available
        if device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA not available, falling back to CPU")
            device = "cpu"
            
        self.device = device
        
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name, device=device)
        self.model.max_seq_length = max_length
        
        logger.info(f"Model loaded on {device}")
        logger.info(f"Embedding dimension: {self.model.get_sentence_embedding_dimension()}")
        
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings."""
        return self.model.get_sentence_embedding_dimension()
        
    def encode(
        self,
        texts: Union[str, List[str]],
        show_progress: bool = False
    ) -> Union[List[float], List[List[float]]]:
        """
        Generate embeddings for text(s).
        
        Args:
            texts: Single text or list of texts
            show_progress: Show progress bar
            
        Returns:
            Embedding vector(s)
        """
        # Handle single text
        single_text = isinstance(texts, str)
        if single_text:
            texts = [texts]
            
        # For E5 models, add instruction prefix for better performance
        if "e5" in self.model_name.lower():
            texts = [f"passage: {text}" for text in texts]
            
        # Generate embeddings
        embeddings = self.model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=show_progress,
            normalize_embeddings=self.normalize,
            convert_to_numpy=True
        )
        
        # Convert to list
        embeddings = embeddings.tolist()
        
        # Return single embedding if single text was provided
        if single_text:
            return embeddings[0]
            
        return embeddings
        
    def encode_query(self, query: str) -> List[float]:
        """
        Encode a search query.
        
        For E5 models, uses "query:" prefix instead of "passage:"
        
        Args:
            query: Search query text
            
        Returns:
            Query embedding vector
        """
        # For E5 models, use query prefix
        if "e5" in self.model_name.lower():
            query = f"query: {query}"
            
        embedding = self.model.encode(
            query,
            normalize_embeddings=self.normalize,
            convert_to_numpy=True
        )
        
        return embedding.tolist()
        
    def encode_batch(
        self,
        texts: List[str],
        show_progress: bool = True
    ) -> List[List[float]]:
        """
        Encode a batch of texts with progress bar.
        
        Args:
            texts: List of texts to encode
            show_progress: Show progress bar
            
        Returns:
            List of embedding vectors
        """
        return self.encode(texts, show_progress=show_progress)


if __name__ == "__main__":
    # Test the embeddings generator
    logging.basicConfig(level=logging.INFO)
    
    # Test with a smaller model for quick testing
    generator = EmbeddingsGenerator(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        device="cpu"
    )
    
    test_texts = [
        "Bu Kanun, tüketicilerin korunması amacıyla düzenlenmiştir.",
        "Madde 5'te belirtilen hükümler uygulanır."
    ]
    
    embeddings = generator.encode(test_texts)
    print(f"\nGenerated {len(embeddings)} embeddings")
    print(f"Embedding dimension: {len(embeddings[0])}")
    
    # Test query encoding
    query = "tüketici hakları nedir?"
    query_emb = generator.encode_query(query)
    print(f"Query embedding dimension: {len(query_emb)}")
