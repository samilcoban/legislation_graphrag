#!/usr/bin/env python3
"""
Database Setup Script

Sets up Neo4j and Qdrant databases for the GraphRAG system.
"""

import sys
from pathlib import Path
import subprocess
import time
from rich.console import Console
from rich.panel import Panel

console = Console()


def check_neo4j():
    """Check if Neo4j is running."""
    try:
        import neo4j
        from neo4j import GraphDatabase
        
        # Try to connect
        driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "mevzuat2024"))
        with driver.session() as session:
            session.run("RETURN 1")
        driver.close()
        
        return True, "Neo4j is running"
    except Exception as e:
        return False, f"Neo4j error: {e}"


def check_qdrant():
    """Check if Qdrant is running."""
    try:
        from qdrant_client import QdrantClient
        
        client = QdrantClient(host="localhost", port=6333)
        client.get_collections()
        
        return True, "Qdrant is running"
    except Exception as e:
        return False, f"Qdrant error: {e}"


def print_neo4j_instructions():
    """Print Neo4j setup instructions."""
    instructions = """
**Neo4j Kurulumu:**

1. Docker ile çalıştırma (önerilen):
```bash
docker run -d \\
    --name neo4j \\
    -p 7474:7474 -p 7687:7687 \\
    -e NEO4J_AUTH=neo4j/mevzuat2024 \\
    neo4j:latest
```

2. Tarayıcıda açın: http://localhost:7474
3. Kullanıcı adı: neo4j, Şifre: mevzuat2024

**Alternatif: Manuel kurulum**
- https://neo4j.com/download/ adresinden indirin
- Kurulumu yapın ve başlatın
- Şifreyi 'mevzuat2024' olarak ayarlayın
    """
    console.print(Panel(instructions, title="Neo4j Kurulum Talimatları", border_style="blue"))


def print_qdrant_instructions():
    """Print Qdrant setup instructions."""
    instructions = """
**Qdrant Kurulumu:**

1. Docker ile çalıştırma (önerilen):
```bash
docker run -d \\
    --name qdrant \\
    -p 6333:6333 \\
    qdrant/qdrant:latest
```

2. Dashboard: http://localhost:6333/dashboard

**Alternatif: Manuel kurulum**
```bash
# Cargo ile kurulum
cargo install qdrant

# Çalıştırma
qdrant
```
    """
    console.print(Panel(instructions, title="Qdrant Kurulum Talimatları", border_style="blue"))


def main():
    """Main setup function."""
    console.print("\n[bold blue]═══ Veritabanı Kurulum Kontrolü ═══[/bold blue]\n")
    
    # Check Neo4j
    console.print("[cyan]Neo4j kontrol ediliyor...[/cyan]")
    neo4j_ok, neo4j_msg = check_neo4j()
    
    if neo4j_ok:
        console.print(f"[green]✓ {neo4j_msg}[/green]")
    else:
        console.print(f"[red]✗ {neo4j_msg}[/red]\n")
        print_neo4j_instructions()
        
    # Check Qdrant
    console.print("\n[cyan]Qdrant kontrol ediliyor...[/cyan]")
    qdrant_ok, qdrant_msg = check_qdrant()
    
    if qdrant_ok:
        console.print(f"[green]✓ {qdrant_msg}[/green]")
    else:
        console.print(f"[red]✗ {qdrant_msg}[/red]\n")
        print_qdrant_instructions()
        
    # Summary
    console.print("\n[bold]Durum Özeti:[/bold]")
    console.print(f"Neo4j: {'[green]✓ Hazır[/green]' if neo4j_ok else '[red]✗ Kurulum gerekli[/red]'}")
    console.print(f"Qdrant: {'[green]✓ Hazır[/green]' if qdrant_ok else '[red]✗ Kurulum gerekli[/red]'}")
    
    if neo4j_ok and qdrant_ok:
        console.print("\n[bold green]✓ Tüm veritabanları hazır![/bold green]")
        console.print("\nSonraki adım: python scripts/index_documents.py")
    else:
        console.print("\n[yellow]Lütfen eksik veritabanlarını kurun ve tekrar çalıştırın.[/yellow]")


if __name__ == "__main__":
    main()
