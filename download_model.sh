#!/bin/bash
# Alternative: Download model using huggingface-cli (more reliable)

echo "=== Downloading Turkish LLM Model ==="
echo ""

# Install huggingface-hub if not present
pip install -q huggingface-hub

# Download using huggingface-cli
echo "Downloading Turkish-Llama-8B-Q4_K_M (4.7GB)..."
echo "This may take 10-20 minutes depending on your connection"
echo ""

mkdir -p models

# Use huggingface-cli for reliable download
huggingface-cli download TheBloke/Turkish-Llama-8B-GGUF turkish-llama-8b.Q4_K_M.gguf \
    --local-dir models \
    --local-dir-use-symlinks False

# Rename if needed
if [ -f "models/turkish-llama-8b.Q4_K_M.gguf" ]; then
    mv models/turkish-llama-8b.Q4_K_M.gguf models/turkish-llama-8b-q4_k_m.gguf
fi

echo ""
echo "✓ Model downloaded to models/turkish-llama-8b-q4_k_m.gguf"
echo ""
echo "Next: Update config and run indexing"
echo "  sed -i 's|model_path:.*|model_path: \"models/turkish-llama-8b-q4_k_m.gguf\"|' config/config.yaml"
echo "  python scripts/index_documents.py"
