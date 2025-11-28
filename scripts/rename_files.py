#!/usr/bin/env python3
"""
Rename PDFs and Markdowns based on legislation titles

This script reads the title from each markdown file's metadata
and renames both the PDF and markdown files accordingly.
"""

import re
import yaml
from pathlib import Path
import shutil

def sanitize_filename(title):
    """Convert title to safe filename"""
    # Remove special characters, keep Turkish characters
    safe = re.sub(r'[<>:"/\\|?*]', '', title)
    # Replace spaces with underscores
    safe = safe.replace(' ', '_')
    # Limit length
    if len(safe) > 100:
        safe = safe[:100]
    return safe

def extract_title_from_markdown(md_path):
    """Extract title from markdown YAML frontmatter"""
    try:
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract YAML frontmatter
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                frontmatter = yaml.safe_load(parts[1])
                title = frontmatter.get('title', '')
                
                # If title is just a number, try to get the actual title from content
                if title and title.isdigit():
                    # Look for the actual title in the content
                    lines = parts[2].split('\n')
                    for line in lines[:20]:  # Check first 20 lines
                        line = line.strip()
                        if line.startswith('**') and 'KANUN' in line.upper():
                            # Extract title between ** markers
                            title_match = re.search(r'\*\*(.*?)\*\*', line)
                            if title_match:
                                actual_title = title_match.group(1).strip()
                                if len(actual_title) > 10:  # Make sure it's substantial
                                    return actual_title
                
                return title
    except Exception as e:
        print(f"Error reading {md_path}: {e}")
    
    return None

def main():
    pdf_dir = Path("texts")
    md_dir = Path("data/markdown")
    
    print("="*60)
    print("  Renaming Files Based on Legislation Titles")
    print("="*60)
    print()
    
    # Create a mapping file for reference
    mapping = []
    
    # Process each markdown file
    for md_file in md_dir.glob("*.md"):
        original_name = md_file.stem
        
        # Extract title
        title = extract_title_from_markdown(md_file)
        
        if not title or len(title) < 3:
            print(f"⚠️  Skipping {original_name} - no valid title found")
            continue
        
        # Create safe filename
        new_name = sanitize_filename(title)
        
        # Check if PDF exists
        pdf_file = pdf_dir / f"{original_name}.pdf"
        if not pdf_file.exists():
            print(f"⚠️  PDF not found for {original_name}")
            continue
        
        # Rename PDF
        new_pdf = pdf_dir / f"{new_name}.pdf"
        if new_pdf.exists() and new_pdf != pdf_file:
            print(f"⚠️  {new_name}.pdf already exists, skipping")
            continue
        
        # Rename markdown
        new_md = md_dir / f"{new_name}.md"
        if new_md.exists() and new_md != md_file:
            print(f"⚠️  {new_name}.md already exists, skipping")
            continue
        
        try:
            # Rename files
            if pdf_file != new_pdf:
                shutil.move(str(pdf_file), str(new_pdf))
            if md_file != new_md:
                shutil.move(str(md_file), str(new_md))
            
            print(f"✓ {original_name} → {new_name}")
            mapping.append(f"{original_name} → {new_name} ({title})")
            
        except Exception as e:
            print(f"❌ Error renaming {original_name}: {e}")
    
    # Save mapping
    with open("file_rename_mapping.txt", 'w', encoding='utf-8') as f:
        f.write("File Rename Mapping\n")
        f.write("="*60 + "\n\n")
        for line in mapping:
            f.write(line + "\n")
    
    print()
    print("="*60)
    print(f"✅ Renamed {len(mapping)} files")
    print("📄 Mapping saved to file_rename_mapping.txt")
    print("="*60)

if __name__ == "__main__":
    main()
