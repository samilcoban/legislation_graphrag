#!/usr/bin/env python3
"""
Command-Line Interface for Legislation Q&A System

Interactive CLI for querying Turkish legislation documents.
"""

import sys
from pathlib import Path
import logging
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich import print as rprint

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from query_engine import QueryEngine

console = Console()


def print_banner():
    """Print welcome banner."""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║        Türk Mevzuatı GraphRAG Soru-Cevap Sistemi        ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold blue")


def print_help():
    """Print help information."""
    help_text = """
**Komutlar:**
- Soru sormak için doğrudan yazın
- `/help` - Bu yardım mesajını göster
- `/status` - Sistem durumunu göster
- `/strategy <vector|graph|hybrid>` - Arama stratejisini değiştir
- `/clear` - Ekranı temizle
- `/exit` veya `/quit` - Çıkış

**Örnek Sorular:**
- Tüketici kimdir?
- Satıcının yükümlülükleri nelerdir?
- Gümrük vergisi nasıl hesaplanır?
    """
    console.print(Panel(Markdown(help_text), title="Yardım", border_style="green"))


def main():
    """Main CLI loop."""
    # Setup logging
    logging.basicConfig(
        level=logging.WARNING,  # Only show warnings and errors in CLI
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print_banner()
    
    # Initialize query engine
    console.print("\n[yellow]Sistem başlatılıyor...[/yellow]")
    
    try:
        engine = QueryEngine()
        console.print("[green]✓ Sistem hazır![/green]\n")
    except Exception as e:
        console.print(f"[red]✗ Hata: {e}[/red]")
        console.print("\n[yellow]Lütfen şunları kontrol edin:[/yellow]")
        console.print("1. Neo4j veritabanı çalışıyor mu?")
        console.print("2. Qdrant veritabanı çalışıyor mu?")
        console.print("3. Belgeler indekslenmiş mi?")
        console.print("4. LLM modeli indirilmiş mi?")
        return
        
    # Print initial help
    console.print("[dim]Yardım için /help yazın[/dim]\n")
    
    # Current strategy
    strategy = "hybrid"
    
    # Main loop
    while True:
        try:
            # Get user input
            question = Prompt.ask("\n[bold cyan]Soru[/bold cyan]")
            
            if not question.strip():
                continue
                
            # Handle commands
            if question.startswith("/"):
                command = question.lower().strip()
                
                if command in ["/exit", "/quit"]:
                    console.print("\n[yellow]Görüşmek üzere![/yellow]")
                    break
                    
                elif command == "/help":
                    print_help()
                    continue
                    
                elif command == "/status":
                    status = engine.get_system_status()
                    console.print(Panel(str(status), title="Sistem Durumu", border_style="blue"))
                    continue
                    
                elif command.startswith("/strategy"):
                    parts = command.split()
                    if len(parts) == 2 and parts[1] in ["vector", "graph", "hybrid"]:
                        strategy = parts[1]
                        console.print(f"[green]Strateji değiştirildi: {strategy}[/green]")
                    else:
                        console.print("[red]Geçersiz strateji. Kullanım: /strategy <vector|graph|hybrid>[/red]")
                    continue
                    
                elif command == "/clear":
                    console.clear()
                    print_banner()
                    continue
                    
                else:
                    console.print(f"[red]Bilinmeyen komut: {command}[/red]")
                    console.print("[dim]Yardım için /help yazın[/dim]")
                    continue
                    
            # Process question
            console.print("\n[yellow]Yanıt hazırlanıyor...[/yellow]\n")
            
            try:
                result = engine.query(
                    question=question,
                    strategy=strategy,
                    include_citations=True
                )
                
                # Display answer
                console.print(Panel(
                    Markdown(result["answer"]),
                    title=f"Yanıt ({result['retrieved_chunks']} kaynak kullanıldı)",
                    border_style="green"
                ))
                
            except Exception as e:
                console.print(f"[red]Hata oluştu: {e}[/red]")
                logging.exception("Query error")
                
        except KeyboardInterrupt:
            console.print("\n\n[yellow]Çıkış yapılıyor...[/yellow]")
            break
        except EOFError:
            break
            
    # Cleanup
    engine.close()


if __name__ == "__main__":
    main()
