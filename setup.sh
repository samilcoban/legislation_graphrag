#!/bin/bash
# Setup script for GraphRAG Legislation System
# Uses existing 'graph' conda environment

set -e  # Exit on error

echo "=== Setting up GraphRAG Legislation System ==="
echo ""

# Activate the graph environment
echo "Activating 'graph' conda environment..."
source ~/anaconda3/etc/profile.d/conda.sh
conda activate graph

echo "Python version: $(python --version)"
echo ""

# Install/upgrade core dependencies
echo "Installing core dependencies..."
pip install --upgrade pip

# PDF Processing
echo "Installing PDF processing libraries..."
pip install pymupdf4llm PyMuPDF

# Graph Database
echo "Installing Neo4j driver..."
pip install neo4j

# Vector Database
echo "Installing Qdrant client..."
pip install qdrant-client

# Embeddings and NLP
echo "Installing NLP libraries..."
pip install sentence-transformers transformers torch --upgrade

# LLM Inference (OPTIONAL - Skip for quick demo)
# Uncomment if you want to install LLM support later:
# echo "Installing llama-cpp-python with CUDA support..."
# CMAKE_ARGS="-DGGML_CUDA=on" pip install llama-cpp-python --force-reinstall --no-cache-dir

# API and Web
echo "Installing FastAPI..."
pip install fastapi uvicorn pydantic

# Utilities
echo "Installing utilities..."
pip install pyyaml python-dotenv rich tqdm

# Testing
echo "Installing testing tools..."
pip install pytest pytest-asyncio

echo ""
echo "=== Installation Complete ==="
echo ""
echo "Next steps:"
echo "1. Start Neo4j database (see docs/SETUP.md)"
echo "2. Start Qdrant database (see docs/SETUP.md)"
echo "3. Download Turkish LLM model (see docs/SETUP.md)"
echo "4. Run: python scripts/index_documents.py"
echo ""
