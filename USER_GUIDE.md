# How to Use Your GraphRAG Legislation Q&A System

## ✅ System Status

Your system is currently **indexing** the final step (vector database). Once complete, you'll have:
- ✅ 218 legislation PDFs indexed
- ✅ 6,454 text chunks
- ✅ 12,287 cross-references detected
- ✅ Semantic search ready
- ✅ Turkish LLM ready for answers

## 🚀 Launch the Web Interface

Once indexing completes, run:

```bash
conda activate graph
python src/web_ui.py
```

Then open in your browser: **http://localhost:5000**

## 🎯 How to Use the Web UI

### Main Features

1. **Search Box**: Type your question in Turkish
2. **Example Queries**: Click pre-made example buttons
3. **Results**: See relevant legislation with match scores
4. **Preview**: Read excerpts from matching documents

### Example Queries to Try

```
Tüketici kimdir?
Satıcının yükümlülükleri nelerdir?
Gümrük vergisi nasıl hesaplanır?
İhracatta hangi belgeler gereklidir?
Esnaf ve sanatkar tanımı nedir?
```

### Understanding Results

Each result shows:
- **Title**: Legislation name
- **Score**: Match percentage (higher = more relevant)
- **Preview**: Text excerpt showing why it matched

## 🖥️ Alternative: Command Line Interface

For a text-based interface:

```bash
conda activate graph
python src/cli.py
```

Commands:
- Type your question and press Enter
- Type `exit` or `quit` to close
- Type `help` for more commands

## 📊 What the System Does

### 1. When You Ask a Question

```
You: "Tüketici hakları nelerdir?"
```

### 2. System Process

1. **Converts** your question to a vector embedding
2. **Searches** through 6,454 chunks for similar content
3. **Finds** the most relevant legislation sections
4. **Ranks** results by relevance score
5. **Shows** you the top matches with previews

### 3. With LLM (if installed)

If you have the Turkish LLM installed:
1. System retrieves relevant chunks
2. LLM reads the chunks
3. LLM generates a formal Turkish answer
4. Answer includes citations to source legislation

## 🔧 Troubleshooting

### Web UI Won't Start

```bash
# Make sure no other process is using port 5000
pkill -f web_ui.py
python src/web_ui.py
```

### No Results Found

- Try simpler keywords
- Use Turkish language
- Check if indexing completed successfully

### Slow Performance

- First query is slower (loading models)
- Subsequent queries are faster
- CPU mode is slower than GPU but works

## 📁 Your Renamed Files

202 of your PDFs were renamed to use legislation titles:
- Check `file_rename_mapping.txt` for the full list
- Example: `34136.pdf` → `DİLEKÇE_HAKKININ_KULLANILMASINA_DAİR_KANUN.pdf`

## 🎓 Tips for Best Results

### Good Questions
✅ "Tüketici kimdir?"
✅ "Gümrük vergisi oranları"
✅ "İhracat belgeleri nelerdir?"

### Less Effective
❌ "Kanun" (too vague)
❌ "Bilgi ver" (not specific)
❌ Very long, complex questions

### Best Practice
- Be specific but concise
- Use key legal terms
- Ask one thing at a time
- Use Turkish language

## 🌐 Web UI Features

### Beautiful Design
- Purple gradient theme
- Responsive layout
- Real-time search
- Match score indicators

### Example Query Buttons
Click any example to instantly search:
- Tüketici kimdir?
- Satıcının yükümlülükleri
- Gümrük vergisi
- İhracat belgeleri
- Esnaf tanımı

### Results Display
- **Card-based layout**: Each result in its own card
- **Hover effects**: Cards highlight on mouse over
- **Score badges**: Purple badges show match percentage
- **Preview text**: First 300 characters of matching content

## 📈 System Capabilities

### What It Can Do
✅ Search 218 legislation documents
✅ Find relevant sections quickly
✅ Show match confidence scores
✅ Handle Turkish language perfectly
✅ Detect cross-references between laws
✅ Work completely offline

### What It Cannot Do
❌ Provide legal advice
❌ Interpret ambiguous laws
❌ Update automatically (manual reindex needed)
❌ Handle non-Turkish queries well

## 🔄 Updating the System

### Adding New Legislation

1. Add PDF to `texts/` folder
2. Run indexing:
   ```bash
   python scripts/index_fast.py
   ```
3. Restart web UI

### Reindexing Everything

```bash
# Clear old data
rm -rf data/qdrant_storage/collection/legislation_chunks
rm -rf data/neo4j_storage/*

# Reindex
python scripts/index_fast.py
```

## 💡 Advanced Usage

### Check System Stats

```python
from qdrant_client import QdrantClient

client = QdrantClient(path="data/qdrant_storage")
info = client.get_collection("legislation_chunks")
print(f"Total vectors: {info.points_count}")
```

### View Graph Stats

```python
from src.graph.embedded_graph import EmbeddedGraphStore

graph = EmbeddedGraphStore("data/neo4j_storage")
stats = graph.get_statistics()
print(stats)
```

## 🎬 Quick Start Checklist

- [ ] Wait for indexing to complete
- [ ] Run `python src/web_ui.py`
- [ ] Open http://localhost:5000
- [ ] Try an example query
- [ ] Check the results
- [ ] Enjoy your GraphRAG system!

---

**You're all set!** Once indexing completes, your offline Turkish legislation Q&A system will be ready to use. 🚀
