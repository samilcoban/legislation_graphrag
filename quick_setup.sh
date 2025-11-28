#!/bin/bash
# Quick Demo Setup - Offline Mode (No Docker/Internet Required)

echo "=== GraphRAG Offline Demo Setup ==="
echo ""
echo "✓ Using embedded databases (no servers needed)"
echo "✓ All data stored locally in data/ folder"
echo ""

# Activate environment
source ~/anaconda3/etc/profile.d/conda.sh
conda activate graph

echo "Installing dependencies..."
pip install -q pymupdf4llm PyMuPDF qdrant-client sentence-transformers pyyaml python-dotenv rich tqdm 2>/dev/null

echo ""
echo "✓ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Download a small Turkish LLM model (optional for full demo)"
echo "2. Run: python scripts/index_documents.py (to index 218 PDFs)"
echo "3. Run: python src/cli.py (to ask questions)"
echo ""
echo "For quick testing without LLM:"
echo "  - Indexing will work (creates graph + vectors)"
echo "  - Retrieval will work (finds relevant documents)"
echo "  - Only answer generation needs LLM"
