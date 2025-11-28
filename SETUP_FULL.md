# Full System Setup Guide

## 🚀 Complete Setup (One Command)

Run this to download the model and process all 218 PDFs:

```bash
./full_setup.sh
```

**What it does:**
1. Downloads Turkish-Llama-8B model (4.7GB) - ~10-20 minutes
2. Installs llama-cpp-python
3. Updates configuration
4. Processes all 218 PDFs - ~45-60 minutes

**Total time: ~60-80 minutes**

---

## 📊 Or Do It Step by Step

### Step 1: Download Model (10-20 min)

```bash
mkdir -p models
cd models
wget -c https://huggingface.co/TheBloke/Turkish-Llama-8B-GGUF/resolve/main/turkish-llama-8b.Q4_K_M.gguf \
     -O turkish-llama-8b-q4_k_m.gguf
cd ..
```

### Step 2: Install LLM Library

```bash
pip install llama-cpp-python
```

### Step 3: Process All PDFs (45-60 min)

```bash
python scripts/index_documents.py
```

---

## 🌐 Launch the Web UI

After indexing is complete:

### Option 1: Beautiful Web Interface (Recommended)
```bash
python src/web_ui.py
```
Then open: **http://localhost:5000**

Features:
- 🎨 Beautiful gradient design
- 🔍 Real-time search
- 📊 Match scores
- 💡 Example queries
- 📱 Responsive layout

### Option 2: Command Line Interface
```bash
python src/cli.py
```

Interactive terminal interface with commands.

---

## ⚡ Quick Test (Without Full Indexing)

Already works with the 5 PDFs from quick demo:

```bash
python src/web_ui.py
```

You can test the UI immediately while the full indexing runs in another terminal!

---

## 📝 Current Status

✅ Quick demo working (5 PDFs indexed)  
⏳ Full system ready to set up (218 PDFs)  
✅ Web UI created and ready  
✅ All dependencies installed  

---

## 🎯 Recommended Workflow

**For immediate demo:**
```bash
# Terminal 1: Start web UI with current data
python src/web_ui.py

# Terminal 2: Run full indexing in background
./full_setup.sh
```

This way you can show the UI immediately, and it will have more data as indexing progresses!
