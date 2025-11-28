#!/bin/bash
# Full System Setup - Download Models and Process All PDFs

set -e

echo "=== GraphRAG Full System Setup ==="
echo ""

# Step 1: Download Turkish LLM Model
echo "📥 Step 1: Downloading Turkish LLM Model..."
echo "This will download ~4.7GB - may take 10-20 minutes"
echo ""

mkdir -p models
cd models

# Download Turkish-Llama-8B Q4_K_M (smaller, faster)
if [ ! -f "turkish-llama-8b-q4_k_m.gguf" ]; then
    echo "Downloading Turkish-Llama-8B (Q4_K_M quantization)..."
    # Use direct CDN link
    wget -c https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q4_K_M.gguf?download=true \
         -O turkish-llama-8b-q4_k_m.gguf
    echo "✓ Model downloaded"
else
    echo "✓ Model already exists"
fi

cd ..

# Step 2: Install llama-cpp-python (without CUDA for simplicity)
echo ""
echo "📦 Step 2: Installing LLM inference library..."
pip install llama-cpp-python --quiet

# Step 3: Update config to use downloaded model
echo ""
echo "⚙️  Step 3: Updating configuration..."
sed -i 's|model_path:.*|model_path: "models/turkish-llama-8b-q4_k_m.gguf"|' config/config.yaml
sed -i 's|n_gpu_layers:.*|n_gpu_layers: 0  # CPU mode for stability|' config/config.yaml

echo "✓ Configuration updated"

# Step 4: Process all PDFs
echo ""
echo "📚 Step 4: Processing all 218 PDFs..."
echo "This will take ~45-60 minutes"
echo ""

python scripts/index_documents.py

echo ""
echo "=== Setup Complete! ==="
echo ""
echo "Your system is ready!"
echo ""
echo "To start asking questions:"
echo "  python src/cli.py"
echo ""
