"""
PDF to Markdown Converter for Turkish Legislation Documents

Converts PDF legislation files to structured Markdown while preserving
document hierarchy and metadata.
"""

import pymupdf4llm
import pymupdf as fitz
from pathlib import Path
from typing import Dict, Optional
import re
import logging

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Process PDF legislation documents to Markdown format."""
    
    def __init__(self, output_dir: str = "data/markdown"):
        """
        Initialize PDF processor.
        
        Args:
            output_dir: Directory to save converted markdown files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def extract_metadata(self, pdf_path: Path) -> Dict[str, str]:
        """
        Extract metadata from PDF document.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary containing document metadata
        """
        metadata = {
            "filename": pdf_path.stem,
            "title": "",
            "author": "",
            "subject": "",
            "keywords": "",
            "creation_date": "",
        }
        
        try:
            doc = fitz.open(pdf_path)
            pdf_metadata = doc.metadata
            
            metadata.update({
                "title": pdf_metadata.get("title", ""),
                "author": pdf_metadata.get("author", ""),
                "subject": pdf_metadata.get("subject", ""),
                "keywords": pdf_metadata.get("keywords", ""),
                "creation_date": pdf_metadata.get("creationDate", ""),
            })
            
            # If title is empty, try to extract from filename
            if not metadata["title"]:
                # Convert filename to title (e.g., "gumruk_kanunu" -> "Gümrük Kanunu")
                title = pdf_path.stem.replace("_", " ").title()
                metadata["title"] = title
                
            doc.close()
            
        except Exception as e:
            logger.warning(f"Could not extract metadata from {pdf_path}: {e}")
            
        return metadata
    
    def convert_to_markdown(self, pdf_path: Path) -> tuple[str, Dict[str, str]]:
        """
        Convert PDF to Markdown format.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (markdown_content, metadata)
        """
        logger.info(f"Converting {pdf_path.name} to Markdown...")
        
        # Extract metadata first
        metadata = self.extract_metadata(pdf_path)
        
        try:
            # Use pymupdf4llm for high-quality conversion
            markdown_content = pymupdf4llm.to_markdown(
                str(pdf_path),
                page_chunks=False,  # Get full document
                write_images=False,  # Skip images for now
                show_progress=False
            )
            
            # Add metadata header to markdown
            header = self._create_metadata_header(metadata)
            full_content = header + "\n\n" + markdown_content
            
            logger.info(f"Successfully converted {pdf_path.name}")
            return full_content, metadata
            
        except Exception as e:
            logger.error(f"Error converting {pdf_path}: {e}")
            raise
    
    def _create_metadata_header(self, metadata: Dict[str, str]) -> str:
        """Create YAML frontmatter header for markdown."""
        header = "---\n"
        for key, value in metadata.items():
            if value:
                # Escape quotes in values
                value = str(value).replace('"', '\\"')
                header += f'{key}: "{value}"\n'
        header += "---"
        return header
    
    def process_pdf(self, pdf_path: Path, save: bool = True) -> tuple[str, Dict[str, str]]:
        """
        Process a single PDF file.
        
        Args:
            pdf_path: Path to PDF file
            save: Whether to save the markdown file
            
        Returns:
            Tuple of (markdown_content, metadata)
        """
        markdown_content, metadata = self.convert_to_markdown(pdf_path)
        
        if save:
            output_path = self.output_dir / f"{pdf_path.stem}.md"
            output_path.write_text(markdown_content, encoding="utf-8")
            logger.info(f"Saved markdown to {output_path}")
            
        return markdown_content, metadata
    
    def process_directory(self, pdf_dir: Path) -> Dict[str, tuple[str, Dict]]:
        """
        Process all PDF files in a directory.
        
        Args:
            pdf_dir: Directory containing PDF files
            
        Returns:
            Dictionary mapping filenames to (markdown_content, metadata) tuples
        """
        results = {}
        pdf_files = list(pdf_dir.glob("*.pdf"))
        
        logger.info(f"Found {len(pdf_files)} PDF files in {pdf_dir}")
        
        for pdf_path in pdf_files:
            try:
                markdown_content, metadata = self.process_pdf(pdf_path)
                results[pdf_path.stem] = (markdown_content, metadata)
            except Exception as e:
                logger.error(f"Failed to process {pdf_path.name}: {e}")
                continue
                
        logger.info(f"Successfully processed {len(results)}/{len(pdf_files)} files")
        return results


if __name__ == "__main__":
    # Test the processor
    logging.basicConfig(level=logging.INFO)
    
    processor = PDFProcessor()
    current_dir = Path(".")
    
    # Process all PDFs in current directory
    results = processor.process_directory(current_dir)
    
    print(f"\nProcessed {len(results)} documents:")
    for filename, (content, metadata) in results.items():
        print(f"  - {filename}: {len(content)} characters, title: {metadata['title']}")
