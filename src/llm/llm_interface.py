"""
LLM Interface for Turkish Legislation Q&A

Manages local LLM inference using llama-cpp-python with GPU acceleration.
"""

from llama_cpp import Llama
from typing import Optional, Iterator, Dict
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class LLMInterface:
    """Interface for local LLM inference."""
    
    def __init__(
        self,
        model_path: str,
        n_ctx: int = 4096,
        n_gpu_layers: int = 20,
        n_threads: int = 6,
        temperature: float = 0.3,
        top_p: float = 0.9,
        max_tokens: int = 1024,
        repeat_penalty: float = 1.1,
        verbose: bool = False
    ):
        """
        Initialize LLM interface.
        
        Args:
            model_path: Path to GGUF model file
            n_ctx: Context window size
            n_gpu_layers: Number of layers to offload to GPU (0 for CPU only)
            n_threads: Number of CPU threads
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            max_tokens: Maximum tokens to generate
            repeat_penalty: Repetition penalty
            verbose: Enable verbose logging
        """
        self.model_path = Path(model_path)
        self.n_ctx = n_ctx
        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens
        self.repeat_penalty = repeat_penalty
        
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model file not found: {model_path}\n"
                f"Please download a Turkish LLM model (e.g., Turkish-Llama-8b) "
                f"and place it in the models/ directory."
            )
            
        logger.info(f"Loading LLM from {model_path}")
        logger.info(f"GPU layers: {n_gpu_layers}, Threads: {n_threads}")
        
        try:
            self.llm = Llama(
                model_path=str(self.model_path),
                n_ctx=n_ctx,
                n_gpu_layers=n_gpu_layers,
                n_threads=n_threads,
                verbose=verbose
            )
            logger.info("LLM loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load LLM: {e}")
            raise
            
    def generate(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stop: Optional[list] = None
    ) -> str:
        """
        Generate text from prompt.
        
        Args:
            prompt: Input prompt
            temperature: Override default temperature
            max_tokens: Override default max tokens
            stop: Stop sequences
            
        Returns:
            Generated text
        """
        temp = temperature if temperature is not None else self.temperature
        max_tok = max_tokens if max_tokens is not None else self.max_tokens
        
        logger.debug(f"Generating with temp={temp}, max_tokens={max_tok}")
        
        try:
            response = self.llm(
                prompt,
                temperature=temp,
                top_p=self.top_p,
                max_tokens=max_tok,
                repeat_penalty=self.repeat_penalty,
                stop=stop or [],
                echo=False
            )
            
            generated_text = response["choices"][0]["text"]
            logger.debug(f"Generated {len(generated_text)} characters")
            
            return generated_text.strip()
            
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            raise
            
    def generate_stream(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stop: Optional[list] = None
    ) -> Iterator[str]:
        """
        Generate text with streaming.
        
        Args:
            prompt: Input prompt
            temperature: Override default temperature
            max_tokens: Override default max tokens
            stop: Stop sequences
            
        Yields:
            Generated text tokens
        """
        temp = temperature if temperature is not None else self.temperature
        max_tok = max_tokens if max_tokens is not None else self.max_tokens
        
        try:
            stream = self.llm(
                prompt,
                temperature=temp,
                top_p=self.top_p,
                max_tokens=max_tok,
                repeat_penalty=self.repeat_penalty,
                stop=stop or [],
                stream=True,
                echo=False
            )
            
            for output in stream:
                token = output["choices"][0]["text"]
                yield token
                
        except Exception as e:
            logger.error(f"Streaming generation failed: {e}")
            raise
            
    def get_model_info(self) -> Dict[str, any]:
        """
        Get model information.
        
        Returns:
            Dictionary with model metadata
        """
        return {
            "model_path": str(self.model_path),
            "context_size": self.n_ctx,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("LLMInterface module loaded successfully")
    print("\nTo use this module:")
    print("1. Download a Turkish LLM model in GGUF format")
    print("2. Place it in the models/ directory")
    print("3. Update config.yaml with the model path")
    print("\nRecommended models:")
    print("- Turkish-Llama-8b (Q4_K_M or Q8_0)")
    print("- Trendyol-LLM-8B (quantized)")
