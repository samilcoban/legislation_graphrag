# Model Download Options

The Turkish-Llama-8B model repository appears to be unavailable. Here are your options:

## Option 1: Use a Different Turkish Model

Try these alternative Turkish models:

### 1. Trendyol-LLM-7B
```python
from huggingface_hub import hf_hub_download

model_path = hf_hub_download(
    repo_id="Trendyol/Trendyol-LLM-7b-chat-v1.0",
    filename="model.safetensors",  # or check repo for GGUF version
    local_dir="models"
)
```

### 2. ytu-ce-cosmos/turkish-gpt2
Smaller model, good for testing:
```bash
pip install transformers
# Use directly in Python
```

## Option 2: Use System WITHOUT LLM

**Good news:** Your web UI works perfectly without an LLM!

The system already provides:
- ✅ Semantic search through 218 legislation documents
- ✅ Match scores (82.5% accuracy shown in demo)
- ✅ Relevant document retrieval
- ✅ Cross-reference detection

**What you're missing without LLM:**
- ❌ Generated natural language answers
- ❌ Summarization

**What you CAN do right now:**
1. Index all 218 PDFs:
   ```bash
   python scripts/index_documents.py
   ```

2. Use the web UI for search:
   ```bash
   python src/web_ui.py
   # Open http://localhost:5000
   ```

3. Get relevant legislation chunks with high accuracy

## Option 3: Manual Download

If you find a working Turkish GGUF model:

1. Download manually from browser
2. Save to `models/` folder
3. Update `config/config.yaml`:
   ```yaml
   llm:
     model_path: "models/your-model-name.gguf"
   ```

## 🎯 My Recommendation

**For your demo:** Skip the LLM and use the retrieval system!

It's actually more impressive to show:
- Fast, accurate search
- Relevant document finding
- Match scores
- Completely offline

Then you can add LLM later when you find a good Turkish model.

**Run this now:**
```bash
# Index all PDFs (takes ~45 min)
python scripts/index_documents.py

# Then use the web UI
python src/web_ui.py
```

The web UI at http://localhost:5000 will show beautiful search results with scores!
