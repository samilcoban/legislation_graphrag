#!/usr/bin/env python3
"""
Download Turkish LLM Model from HuggingFace

Uses huggingface_hub library to download the model file.
"""

from huggingface_hub import hf_hub_download
import os

print("="*60)
print("  Downloading Trendyol Turkish LLM Model")
print("="*60)
print()
print("Model: sayhan/Trendyol-LLM-7b-base-v0.1-GGUF")
print("File: trendyol-llm-7b-base-v0.1.Q4_K_M.gguf")
print("Size: ~4.1GB")
print()
print("This may take 10-20 minutes depending on your connection...")
print()

# Create models directory
os.makedirs("models", exist_ok=True)

try:
    # Download the model
    model_path = hf_hub_download(
        repo_id="sayhan/Trendyol-LLM-7b-base-v0.1-GGUF",
        filename="trendyol-llm-7b-base-v0.1.Q4_K_M.gguf",
        local_dir="models",
        local_dir_use_symlinks=False
    )
    
    print()
    print("="*60)
    print("✓ Download Complete!")
    print("="*60)
    print(f"Model saved to: {model_path}")
    print()
    print("Next steps:")
    print("1. Update config:")
    print('   sed -i \'s|model_path:.*|model_path: "models/trendyol-llm-7b-base-v0.1.Q4_K_M.gguf"|\' config/config.yaml')
    print()
    print("2. Install LLM library:")
    print("   pip install llama-cpp-python")
    print()
    print("3. Process PDFs:")
    print("   python scripts/index_documents.py")
    print()
    
except Exception as e:
    print(f"Error downloading model: {e}")
    print()
    print("Alternative: Download manually from:")
    print("https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/tree/main")
    print()
    print("Then save as: models/turkish-llama-8b.Q4_K_M.gguf")
