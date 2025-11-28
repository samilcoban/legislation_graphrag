"""
Context Builder for Legislation Q&A

Assembles retrieved chunks into coherent context for LLM consumption.
"""

from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Build context from retrieved chunks for LLM."""
    
    def __init__(
        self,
        max_tokens: int = 3000,
        include_metadata: bool = True,
        include_citations: bool = True
    ):
        """
        Initialize context builder.
        
        Args:
            max_tokens: Maximum tokens for context (leave room for query + response)
            include_metadata: Include document/article metadata
            include_citations: Include citation information
        """
        self.max_tokens = max_tokens
        self.include_metadata = include_metadata
        self.include_citations = include_citations
        
    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation for Turkish text."""
        words = text.split()
        return int(len(words) * 1.3)  # Turkish words ~1.3 tokens average
        
    def build_context(
        self,
        query: str,
        retrieved_chunks: List[Dict]
    ) -> Tuple[str, List[Dict]]:
        """
        Build context from retrieved chunks.
        
        Args:
            query: User query
            retrieved_chunks: List of retrieved chunks with metadata
            
        Returns:
            Tuple of (context_string, citations)
        """
        if not retrieved_chunks:
            return "İlgili bilgi bulunamadı.", []
            
        context_parts = []
        citations = []
        current_tokens = 0
        
        # Group chunks by document
        chunks_by_doc = {}
        for chunk in retrieved_chunks:
            doc_name = chunk["metadata"].get("filename", "Bilinmeyen Belge")
            if doc_name not in chunks_by_doc:
                chunks_by_doc[doc_name] = []
            chunks_by_doc[doc_name].append(chunk)
            
        # Build context document by document
        for doc_idx, (doc_name, chunks) in enumerate(chunks_by_doc.items()):
            # Add document header
            doc_title = chunks[0]["metadata"].get("title", doc_name)
            doc_header = f"\n### Kaynak {doc_idx + 1}: {doc_title}\n"
            
            header_tokens = self._estimate_tokens(doc_header)
            if current_tokens + header_tokens > self.max_tokens:
                break
                
            context_parts.append(doc_header)
            current_tokens += header_tokens
            
            # Add chunks from this document
            for chunk in chunks:
                chunk_text = chunk["text"]
                chunk_tokens = self._estimate_tokens(chunk_text)
                
                # Check if we have room
                if current_tokens + chunk_tokens > self.max_tokens:
                    break
                    
                # Add article info if available
                article = chunk["metadata"].get("article", "")
                if article and self.include_metadata:
                    chunk_header = f"\n**{article}**\n"
                    context_parts.append(chunk_header)
                    current_tokens += self._estimate_tokens(chunk_header)
                    
                # Add chunk text
                context_parts.append(chunk_text + "\n")
                current_tokens += chunk_tokens
                
                # Store citation
                if self.include_citations:
                    citations.append({
                        "document": doc_title,
                        "article": article,
                        "text_snippet": chunk_text[:200] + "..." if len(chunk_text) > 200 else chunk_text,
                        "score": chunk.get("score", 0.0)
                    })
                    
        # Combine all parts
        context = "".join(context_parts)
        
        logger.info(f"Built context with ~{current_tokens} tokens from {len(citations)} chunks")
        
        return context, citations
        
    def format_citations(self, citations: List[Dict]) -> str:
        """
        Format citations for display.
        
        Args:
            citations: List of citation dictionaries
            
        Returns:
            Formatted citation string
        """
        if not citations:
            return ""
            
        citation_text = "\n\n**Kaynaklar:**\n"
        
        for i, cite in enumerate(citations, 1):
            citation_text += f"{i}. {cite['document']}"
            if cite['article']:
                citation_text += f" - {cite['article']}"
            citation_text += "\n"
            
        return citation_text
        
    def build_context_with_hierarchy(
        self,
        query: str,
        retrieved_chunks: List[Dict]
    ) -> Tuple[str, List[Dict]]:
        """
        Build context preserving document hierarchy.
        
        Similar to build_context but maintains article order and structure.
        
        Args:
            query: User query
            retrieved_chunks: Retrieved chunks
            
        Returns:
            Tuple of (context_string, citations)
        """
        # Sort chunks by document and article number
        sorted_chunks = sorted(
            retrieved_chunks,
            key=lambda x: (
                x["metadata"].get("filename", ""),
                int(x["metadata"].get("article_number", "0") or "0")
            )
        )
        
        return self.build_context(query, sorted_chunks)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Test context builder
    builder = ContextBuilder(max_tokens=500)
    
    test_chunks = [
        {
            "text": "Bu Kanun, tüketicilerin korunması amacıyla düzenlenmiştir.",
            "metadata": {
                "filename": "tuketici_kanunu",
                "title": "Tüketicinin Korunması Hakkında Kanun",
                "article": "Madde 1",
                "article_number": "1"
            },
            "score": 0.95
        },
        {
            "text": "Satıcı, ticari veya mesleki amaçlarla hareket eden kişidir.",
            "metadata": {
                "filename": "tuketici_kanunu",
                "title": "Tüketicinin Korunması Hakkında Kanun",
                "article": "Madde 3",
                "article_number": "3"
            },
            "score": 0.85
        }
    ]
    
    context, citations = builder.build_context("tüketici nedir?", test_chunks)
    
    print("Context:")
    print(context)
    print("\nCitations:")
    print(builder.format_citations(citations))
