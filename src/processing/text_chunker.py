"""
Text Chunker for Turkish Legislation Documents

Intelligently chunks legislation text while preserving document structure
and maintaining context across chunk boundaries.
"""

from typing import List, Dict, Tuple
from dataclasses import dataclass
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """Represents a text chunk with metadata."""
    text: str
    metadata: Dict[str, str]
    chunk_id: str
    start_char: int
    end_char: int


class TextChunker:
    """Chunk legislation documents intelligently."""
    
    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 128,
        min_chunk_size: int = 100
    ):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Target size of chunks in tokens (approximate)
            chunk_overlap: Overlap between chunks in tokens
            min_chunk_size: Minimum chunk size in tokens
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        
        # Patterns for structural elements
        self.article_pattern = re.compile(r'^(?:MADDE|Madde)\s+\d+', re.MULTILINE)
        self.section_pattern = re.compile(r'^(?:BÖLÜM|Bölüm|KISIM|Kısım)\s+', re.MULTILINE)
        
    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count (rough approximation).
        Turkish words are typically 1-2 tokens.
        
        Args:
            text: Text to estimate
            
        Returns:
            Estimated token count
        """
        # Simple estimation: split by whitespace and punctuation
        words = re.findall(r'\w+', text)
        # Assume average 1.3 tokens per word for Turkish
        return int(len(words) * 1.3)
    
    def _find_split_points(self, text: str) -> List[int]:
        """
        Find natural split points in text (articles, sections).
        
        Args:
            text: Text to analyze
            
        Returns:
            List of character positions for splits
        """
        split_points = [0]  # Start of document
        
        # Find all article starts
        for match in self.article_pattern.finditer(text):
            split_points.append(match.start())
        
        # Find all section starts
        for match in self.section_pattern.finditer(text):
            split_points.append(match.start())
        
        # Sort and deduplicate
        split_points = sorted(set(split_points))
        split_points.append(len(text))  # End of document
        
        return split_points
    
    def _extract_metadata_from_position(
        self, 
        text: str, 
        position: int,
        doc_metadata: Dict[str, str]
    ) -> Dict[str, str]:
        """
        Extract metadata for a chunk based on its position.
        
        Args:
            text: Full document text
            position: Character position of chunk
            doc_metadata: Document-level metadata
            
        Returns:
            Chunk metadata dictionary
        """
        metadata = doc_metadata.copy()
        
        # Find the article this chunk belongs to
        text_before = text[:position]
        article_matches = list(self.article_pattern.finditer(text_before))
        
        if article_matches:
            last_article = article_matches[-1]
            article_text = text[last_article.start():last_article.end()]
            metadata["article"] = article_text
            
            # Extract article number
            article_num_match = re.search(r'\d+', article_text)
            if article_num_match:
                metadata["article_number"] = article_num_match.group(0)
        
        # Find the section this chunk belongs to
        section_matches = list(self.section_pattern.finditer(text_before))
        if section_matches:
            last_section = section_matches[-1]
            section_text = text[last_section.start():last_section.end()].strip()
            metadata["section"] = section_text
        
        return metadata
    
    def chunk_text(
        self, 
        text: str, 
        doc_metadata: Dict[str, str]
    ) -> List[Chunk]:
        """
        Chunk text while preserving structure.
        
        Args:
            text: Text to chunk
            doc_metadata: Document metadata
            
        Returns:
            List of Chunk objects
        """
        chunks = []
        split_points = self._find_split_points(text)
        
        logger.info(f"Found {len(split_points)-1} structural sections")
        
        # Process each structural section
        for i in range(len(split_points) - 1):
            section_start = split_points[i]
            section_end = split_points[i + 1]
            section_text = text[section_start:section_end]
            
            # If section is small enough, keep as one chunk
            if self._estimate_tokens(section_text) <= self.chunk_size:
                chunk_metadata = self._extract_metadata_from_position(
                    text, section_start, doc_metadata
                )
                
                chunk = Chunk(
                    text=section_text.strip(),
                    metadata=chunk_metadata,
                    chunk_id=f"{doc_metadata.get('filename', 'doc')}_{len(chunks)}",
                    start_char=section_start,
                    end_char=section_end
                )
                chunks.append(chunk)
            else:
                # Split large section into smaller chunks with overlap
                section_chunks = self._split_large_section(
                    section_text, 
                    section_start,
                    text,
                    doc_metadata,
                    len(chunks)
                )
                chunks.extend(section_chunks)
        
        logger.info(f"Created {len(chunks)} chunks from document")
        return chunks
    
    def _split_large_section(
        self,
        section_text: str,
        section_start: int,
        full_text: str,
        doc_metadata: Dict[str, str],
        chunk_counter: int
    ) -> List[Chunk]:
        """
        Split a large section into overlapping chunks.
        
        Args:
            section_text: Text of the section to split
            section_start: Start position in full document
            full_text: Full document text
            doc_metadata: Document metadata
            chunk_counter: Current chunk count for ID generation
            
        Returns:
            List of chunks
        """
        chunks = []
        
        # Split by sentences (rough approximation)
        sentences = re.split(r'(?<=[.!?])\s+', section_text)
        
        current_chunk = []
        current_tokens = 0
        
        for sentence in sentences:
            sentence_tokens = self._estimate_tokens(sentence)
            
            if current_tokens + sentence_tokens > self.chunk_size and current_chunk:
                # Create chunk
                chunk_text = ' '.join(current_chunk)
                chunk_metadata = self._extract_metadata_from_position(
                    full_text, 
                    section_start + section_text.find(current_chunk[0]),
                    doc_metadata
                )
                
                chunk = Chunk(
                    text=chunk_text.strip(),
                    metadata=chunk_metadata,
                    chunk_id=f"{doc_metadata.get('filename', 'doc')}_{chunk_counter + len(chunks)}",
                    start_char=section_start + section_text.find(current_chunk[0]),
                    end_char=section_start + section_text.find(current_chunk[-1]) + len(current_chunk[-1])
                )
                chunks.append(chunk)
                
                # Keep overlap
                overlap_tokens = 0
                overlap_sentences = []
                for sent in reversed(current_chunk):
                    sent_tokens = self._estimate_tokens(sent)
                    if overlap_tokens + sent_tokens <= self.chunk_overlap:
                        overlap_sentences.insert(0, sent)
                        overlap_tokens += sent_tokens
                    else:
                        break
                
                current_chunk = overlap_sentences
                current_tokens = overlap_tokens
            
            current_chunk.append(sentence)
            current_tokens += sentence_tokens
        
        # Add remaining chunk
        if current_chunk and current_tokens >= self.min_chunk_size:
            chunk_text = ' '.join(current_chunk)
            chunk_metadata = self._extract_metadata_from_position(
                full_text,
                section_start + section_text.find(current_chunk[0]),
                doc_metadata
            )
            
            chunk = Chunk(
                text=chunk_text.strip(),
                metadata=chunk_metadata,
                chunk_id=f"{doc_metadata.get('filename', 'doc')}_{chunk_counter + len(chunks)}",
                start_char=section_start + section_text.find(current_chunk[0]),
                end_char=section_start + len(section_text)
            )
            chunks.append(chunk)
        
        return chunks
    
    def chunk_documents(
        self, 
        documents: Dict[str, Tuple[str, Dict[str, str]]]
    ) -> Dict[str, List[Chunk]]:
        """
        Chunk multiple documents.
        
        Args:
            documents: Dictionary mapping doc names to (text, metadata) tuples
            
        Returns:
            Dictionary mapping doc names to chunk lists
        """
        all_chunks = {}
        
        for doc_name, (text, metadata) in documents.items():
            logger.info(f"Chunking {doc_name}...")
            chunks = self.chunk_text(text, metadata)
            all_chunks[doc_name] = chunks
            
        total_chunks = sum(len(chunks) for chunks in all_chunks.values())
        logger.info(f"Created {total_chunks} total chunks from {len(documents)} documents")
        
        return all_chunks


if __name__ == "__main__":
    # Test the chunker
    logging.basicConfig(level=logging.INFO)
    
    chunker = TextChunker(chunk_size=200, chunk_overlap=50)
    
    test_text = """
    MADDE 1 - Bu Kanunun amacı, tüketicilerin korunmasıdır.
    
    MADDE 2 - Bu Kanun kapsamında tüketici, ticari veya mesleki olmayan amaçlarla hareket eden gerçek veya tüzel kişidir.
    
    MADDE 3 - Satıcı, ticari veya mesleki amaçlarla tüketiciye mal sunan veya mal sunanın adına ya da hesabına hareket eden gerçek veya tüzel kişidir.
    """
    
    metadata = {"filename": "test_kanun", "title": "Test Kanunu"}
    chunks = chunker.chunk_text(test_text, metadata)
    
    print(f"\nCreated {len(chunks)} chunks:")
    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i+1}:")
        print(f"  ID: {chunk.chunk_id}")
        print(f"  Article: {chunk.metadata.get('article', 'N/A')}")
        print(f"  Text: {chunk.text[:100]}...")
