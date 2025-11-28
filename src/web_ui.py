#!/usr/bin/env python3
"""
Simple Web UI for GraphRAG Legislation Q&A

Lightweight web interface that works offline without LLM.
Shows retrieval results with sources.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from vector.vector_store import VectorStore
from vector.embeddings import EmbeddingsGenerator
from graph.embedded_graph import GraphQuery
import yaml
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

# Load config
with open("config/config.yaml") as f:
    config = yaml.safe_load(f)

from llm.llm_interface import LLMInterface
from llm.prompt_templates import PromptTemplates

# Initialize components
print("Loading embedding model...")
embeddings = EmbeddingsGenerator(
    model_name=config['embeddings']['model_name'],
    device="cpu",
    batch_size=8
)

print("Connecting to vector store...")
vector_store = VectorStore(
    path=config['qdrant']['path'],
    collection_name=config['qdrant']['collection_name']
)

print("Connecting to graph...")
graph_query = GraphQuery(path=config['neo4j']['path'])

print("Loading LLM...")
try:
    llm = LLMInterface(**config['llm'])
    print("✓ LLM loaded successfully")
except Exception as e:
    print(f"⚠️ LLM load failed: {e}")
    llm = None

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Mevzuat Soru-Cevap Sistemi</title>
    <meta charset="utf-8">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 900px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 { font-size: 28px; margin-bottom: 10px; }
        .header p { opacity: 0.9; font-size: 14px; }
        .content { padding: 30px; }
        .search-box {
            display: flex;
            gap: 10px;
            margin-bottom: 30px;
        }
        input[type="text"] {
            flex: 1;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            transition: border 0.3s;
        }
        input[type="text"]:focus {
            outline: none;
            border-color: #667eea;
        }
        button {
            padding: 15px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            cursor: pointer;
            transition: transform 0.2s;
        }
        button:hover { transform: translateY(-2px); }
        button:active { transform: translateY(0); }
        .loading {
            text-align: center;
            padding: 40px;
            display: none;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 20px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .results { display: none; }
        .answer-box {
            background: #f0f7ff;
            border: 1px solid #cce5ff;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 30px;
            line-height: 1.6;
            color: #333;
        }
        .answer-box h3 {
            color: #0056b3;
            margin-bottom: 10px;
            font-size: 18px;
        }
        .result-card {
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 20px;
            margin-bottom: 15px;
            border-radius: 10px;
            transition: transform 0.2s;
        }
        .result-card:hover { transform: translateX(5px); }
        .result-title {
            font-size: 18px;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }
        .result-score {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            margin-bottom: 10px;
        }
        .result-preview {
            color: #666;
            line-height: 1.6;
            margin-top: 10px;
            font-size: 14px;
        }
        .stats {
            background: #e8f4f8;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
        }
        .example-queries {
            margin-top: 20px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
        }
        .example-queries h3 {
            margin-bottom: 15px;
            color: #333;
        }
        .example-btn {
            display: inline-block;
            margin: 5px;
            padding: 8px 15px;
            background: white;
            border: 2px solid #667eea;
            color: #667eea;
            border-radius: 20px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
        }
        .example-btn:hover {
            background: #667eea;
            color: white;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏛️ Türk Mevzuatı Soru-Cevap Sistemi</h1>
            <p>218 Mevzuat Belgesi | GraphRAG Teknolojisi | Tamamen Yerel</p>
        </div>
        <div class="content">
            <div class="search-box">
                <input type="text" id="query" placeholder="Sorunuzu yazın... (örn: tüketici hakları nelerdir?)" />
                <button onclick="search()">Ara</button>
            </div>
            
            <div class="example-queries">
                <h3>Örnek Sorular:</h3>
                <span class="example-btn" onclick="setQuery('Tüketici kimdir?')">Tüketici kimdir?</span>
                <span class="example-btn" onclick="setQuery('Satıcının yükümlülükleri nelerdir?')">Satıcının yükümlülükleri</span>
                <span class="example-btn" onclick="setQuery('Gümrük vergisi nasıl hesaplanır?')">Gümrük vergisi</span>
                <span class="example-btn" onclick="setQuery('İhracatta hangi belgeler gereklidir?')">İhracat belgeleri</span>
                <span class="example-btn" onclick="setQuery('Esnaf ve sanatkar tanımı')">Esnaf tanımı</span>
            </div>
            
            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p>Mevzuat aranıyor ve cevap oluşturuluyor...</p>
            </div>
            
            <div class="results" id="results"></div>
        </div>
    </div>
    
    <script>
        function setQuery(text) {
            document.getElementById('query').value = text;
            search();
        }
        
        async function search() {
            const query = document.getElementById('query').value;
            if (!query.trim()) return;
            
            document.getElementById('loading').style.display = 'block';
            document.getElementById('results').style.display = 'none';
            
            try {
                const response = await fetch('/search', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({query: query})
                });
                
                const data = await response.json();
                displayResults(data);
            } catch (error) {
                alert('Hata: ' + error.message);
            }
            
            document.getElementById('loading').style.display = 'none';
        }
        
        function displayResults(data) {
            const resultsDiv = document.getElementById('results');
            resultsDiv.style.display = 'block';
            
            let html = '';
            
            if (data.answer) {
                html += '<div class="answer-box">';
                html += '<h3>🤖 Yapay Zeka Cevabı:</h3>';
                html += `<p>${data.answer.replace(/\\n/g, '<br>')}</p>`;
                html += '</div>';
            }
            
            html += '<div class="stats">';
            html += `<strong>${data.results.length} ilgili belge bulundu</strong> `;
            html += `(${(data.time * 1000).toFixed(0)}ms)`;
            html += '</div>';
            
            data.results.forEach((result, i) => {
                html += '<div class="result-card">';
                html += `<div class="result-title">${i+1}. ${result.title}</div>`;
                html += `<span class="result-score">Eşleşme: ${(result.score * 100).toFixed(1)}%</span>`;
                html += `<div class="result-preview">${result.preview}</div>`;
                html += '</div>';
            });
            
            resultsDiv.innerHTML = html;
        }
        
        document.getElementById('query').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') search();
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/search', methods=['POST'])
def search():
    import time
    start = time.time()
    
    data = request.json
    query = data.get('query', '')
    
    # Generate query embedding
    query_emb = embeddings.encode_query(query)
    
    # Search with higher recall for re-ranking
    raw_results = vector_store.search(query_emb, top_k=50, min_score=0.15)
    
    # Keyword boosting (Hybrid Search)
    query_terms = [t.lower() for t in query.split() if len(t) > 3]  # Filter short words
    reranked_results = []
    
    for res in raw_results:
        score = res['score']
        title = res['metadata'].get('title', '').lower()
        text = res['text'].lower()
        
        # Boost for title match (high weight)
        for term in query_terms:
            if term in title:
                score += 0.3  # Significant boost for title match
            if term in text:
                score += 0.05 # Slight boost for text match
                
        res['_final_score'] = score
        reranked_results.append(res)
    
    # Sort by new score
    reranked_results.sort(key=lambda x: x['_final_score'], reverse=True)
    
    # Take top results
    results = reranked_results[:15]
    
    # Generate answer if LLM is available
    answer = None
    if llm and results:
        try:
            # Prepare context
            context_text = ""
            for r in results[:5]:  # Use top 5 for context
                context_text += f"Belge: {r['metadata'].get('title', '')}\n"
                context_text += f"İçerik: {r['text']}\n\n"
            
            # Create prompt
            prompt = PromptTemplates.build_prompt(query, context_text)
            
            # Generate
            answer = llm.generate(prompt, max_tokens=512)
        except Exception as e:
            print(f"Generation error: {e}")
            answer = "Cevap oluşturulurken bir hata oluştu."
    
    # Format results
    formatted = []
    for r in results:
        formatted.append({
            'title': r['metadata'].get('title', 'Bilinmeyen Belge'),
            'score': r['score'],
            'preview': r['text'][:300] + '...'
        })
    
    elapsed = time.time() - start
    
    return jsonify({
        'results': formatted,
        'answer': answer,
        'time': elapsed
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("  Mevzuat Soru-Cevap Web Arayüzü")
    print("="*60)
    print("\n✓ Sistem hazır!")
    print("\n🌐 Tarayıcınızda açın: http://localhost:5000")
    print("\nÇıkmak için Ctrl+C\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
