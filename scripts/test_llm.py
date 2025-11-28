import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import yaml
from llm.llm_interface import LLMInterface

def test_llm():
    # Load config
    with open("config/config.yaml") as f:
        config = yaml.safe_load(f)
    
    print(f"Loading LLM from {config['llm']['model_path']}...")
    try:
        llm = LLMInterface(**config['llm'])
        
        prompt = "Tüketici kimdir? Kısaca açıkla."
        print(f"\nPrompt: {prompt}")
        
        print("Generating...")
        response = ""
        for chunk in llm.generate_stream(prompt):
            print(chunk, end="", flush=True)
            response += chunk
            
        print("\n\n✅ LLM Generation Successful")
        
    except Exception as e:
        print(f"\n❌ LLM Error: {e}")

if __name__ == "__main__":
    test_llm()
