"""
Reference Extractor for Turkish Legislation Documents

Extracts cross-references between legislation documents using pattern matching
for Turkish legal citation formats.
"""

import re
from typing import List, Dict, Set, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class Reference:
    """Represents a legal reference found in text."""
    source_doc: str  # Document containing the reference
    source_location: str  # Where in source (e.g., "Madde 5, Fıkra 2")
    target_doc: str  # Referenced document
    target_location: str  # Referenced location
    reference_text: str  # Original text of reference
    reference_type: str  # Type: LAW, ARTICLE, CLAUSE, REGULATION, etc.


class ReferenceExtractor:
    """Extract legal references from Turkish legislation text."""
    
    # Turkish legal reference patterns
    PATTERNS = {
        "law_number": r"(\d+)\s+sayılı\s+(Kanun|kanun)",
        "article": r"(?:madde|Madde)\s+(\d+)",
        "clause": r"(?:fıkra|Fıkra)\s+(\d+)",
        "subclause": r"(?:bent|Bent)\s+([a-zçğıöşü]\))",
        "regulation": r"([\w\s]+)\s+(?:Yönetmelik|yönetmeliği|Yönetmeliği)",
        "statute": r"([\w\s]+)\s+(?:Tüzük|Tüzüğü|tüzük|tüzüğü)",
        "decree": r"(\d+)\s+sayılı\s+(?:Kanun Hükmünde Kararname|KHK)",
        "article_range": r"(?:madde|Madde)\s+(\d+)\s*(?:ile|-)?\s*(\d+)",
    }
    
    def __init__(self):
        """Initialize reference extractor with compiled patterns."""
        self.compiled_patterns = {
            name: re.compile(pattern, re.UNICODE)
            for name, pattern in self.PATTERNS.items()
        }
        
    def extract_references(
        self, 
        text: str, 
        source_doc: str,
        context_window: int = 100
    ) -> List[Reference]:
        """
        Extract all references from text.
        
        Args:
            text: Text to extract references from
            source_doc: Name of source document
            context_window: Characters of context around reference
            
        Returns:
            List of Reference objects
        """
        references = []
        
        # Extract law references
        for match in self.compiled_patterns["law_number"].finditer(text):
            law_num = match.group(1)
            ref_text = match.group(0)
            
            # Get context to find article/clause if mentioned nearby
            start = max(0, match.start() - context_window)
            end = min(len(text), match.end() + context_window)
            context = text[start:end]
            
            # Look for article in context
            article_match = self.compiled_patterns["article"].search(context)
            target_location = f"Madde {article_match.group(1)}" if article_match else ""
            
            references.append(Reference(
                source_doc=source_doc,
                source_location=self._find_location_in_doc(text, match.start()),
                target_doc=f"{law_num} sayılı Kanun",
                target_location=target_location,
                reference_text=ref_text,
                reference_type="LAW"
            ))
        
        # Extract regulation references
        for match in self.compiled_patterns["regulation"].finditer(text):
            reg_name = match.group(1).strip()
            ref_text = match.group(0)
            
            references.append(Reference(
                source_doc=source_doc,
                source_location=self._find_location_in_doc(text, match.start()),
                target_doc=f"{reg_name} Yönetmeliği",
                target_location="",
                reference_text=ref_text,
                reference_type="REGULATION"
            ))
        
        # Extract internal article references (within same document)
        for match in self.compiled_patterns["article"].finditer(text):
            article_num = match.group(1)
            ref_text = match.group(0)
            
            # Check if this is an internal reference (not part of law number reference)
            # by checking if "sayılı" appears before it
            start = max(0, match.start() - 20)
            before_text = text[start:match.start()]
            
            if "sayılı" not in before_text:
                references.append(Reference(
                    source_doc=source_doc,
                    source_location=self._find_location_in_doc(text, match.start()),
                    target_doc=source_doc,  # Internal reference
                    target_location=f"Madde {article_num}",
                    reference_text=ref_text,
                    reference_type="ARTICLE"
                ))
        
        logger.info(f"Extracted {len(references)} references from {source_doc}")
        return references
    
    def _find_location_in_doc(self, text: str, position: int) -> str:
        """
        Find the structural location (article/clause) at a given position.
        
        Args:
            text: Full document text
            position: Character position
            
        Returns:
            Location string (e.g., "Madde 5")
        """
        # Look backwards from position to find the most recent article marker
        text_before = text[:position]
        
        # Find all article markers before this position
        article_matches = list(self.compiled_patterns["article"].finditer(text_before))
        
        if article_matches:
            last_article = article_matches[-1]
            article_num = last_article.group(1)
            
            # Check for clause within this article
            text_in_article = text[last_article.end():position]
            clause_match = self.compiled_patterns["clause"].search(text_in_article)
            
            if clause_match:
                clause_num = clause_match.group(1)
                return f"Madde {article_num}, Fıkra {clause_num}"
            else:
                return f"Madde {article_num}"
        
        return "Başlangıç"  # Beginning of document
    
    def build_reference_graph(
        self, 
        documents: Dict[str, str]
    ) -> Dict[str, List[Reference]]:
        """
        Build a reference graph from multiple documents.
        
        Args:
            documents: Dictionary mapping document names to their text content
            
        Returns:
            Dictionary mapping document names to their outgoing references
        """
        reference_graph = {}
        
        for doc_name, doc_text in documents.items():
            references = self.extract_references(doc_text, doc_name)
            reference_graph[doc_name] = references
            
        return reference_graph
    
    def get_cross_document_references(
        self, 
        reference_graph: Dict[str, List[Reference]]
    ) -> List[Reference]:
        """
        Filter for cross-document references only.
        
        Args:
            reference_graph: Full reference graph
            
        Returns:
            List of references that point to other documents
        """
        cross_refs = []
        
        for doc_name, references in reference_graph.items():
            for ref in references:
                if ref.target_doc != ref.source_doc:
                    cross_refs.append(ref)
                    
        return cross_refs
    
    def get_reference_statistics(
        self, 
        reference_graph: Dict[str, List[Reference]]
    ) -> Dict[str, int]:
        """
        Get statistics about references.
        
        Args:
            reference_graph: Full reference graph
            
        Returns:
            Dictionary with reference statistics
        """
        total_refs = sum(len(refs) for refs in reference_graph.values())
        cross_refs = len(self.get_cross_document_references(reference_graph))
        internal_refs = total_refs - cross_refs
        
        ref_types = {}
        for references in reference_graph.values():
            for ref in references:
                ref_types[ref.reference_type] = ref_types.get(ref.reference_type, 0) + 1
        
        return {
            "total_references": total_refs,
            "cross_document_references": cross_refs,
            "internal_references": internal_refs,
            "by_type": ref_types,
        }


if __name__ == "__main__":
    # Test the extractor
    logging.basicConfig(level=logging.INFO)
    
    extractor = ReferenceExtractor()
    
    # Test text
    test_text = """
    Bu Kanun, 5237 sayılı Türk Ceza Kanunu'nun 15. maddesine göre düzenlenmiştir.
    Ayrıca, Tüketicinin Korunması Hakkında Kanun'un 4. fıkrası uygulanır.
    Madde 10'da belirtilen hükümler saklıdır.
    """
    
    refs = extractor.extract_references(test_text, "Test Kanunu")
    
    print(f"\nFound {len(refs)} references:")
    for ref in refs:
        print(f"  {ref.reference_type}: {ref.reference_text}")
        print(f"    From: {ref.source_doc} ({ref.source_location})")
        print(f"    To: {ref.target_doc} ({ref.target_location})")
