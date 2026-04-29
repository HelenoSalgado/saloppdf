import os
import json
from pathlib import Path
from lib.markdown_refiner import MarkdownRefiner

def batch_refine(cache_dir, output_dir):
    cache_path = Path(cache_dir)
    output_path = Path(output_dir)
    refiner = MarkdownRefiner(output_dir=output_path)
    
    print(f"[*] Iniciando refino em lote a partir de {cache_dir}...")
    
    count = 0
    # Percorre cada pasta de livro no cache
    for book_dir in cache_path.iterdir():
        if not book_dir.is_dir(): continue
        
        book_name = book_dir.name
        mineru_auto_dir = book_dir / "hybrid_auto"
        
        if not mineru_auto_dir.exists():
            # Tenta encontrar o .md direto se não houver hybrid_auto
            md_files = list(book_dir.glob("*.md"))
            if md_files:
                # Criamos a estrutura esperada pelo refiner se faltar
                mineru_auto_dir = book_dir / "hybrid_auto"
                mineru_auto_dir.mkdir(parents=True, exist_ok=True)
                for f in book_dir.glob("*"):
                    if f.is_file(): os.link(f, mineru_auto_dir / f.name)
            else:
                continue

        print(f"[*] Refinando: {book_name}")
        try:
            refiner.refine(book_name, mineru_auto_dir)
            count += 1
        except Exception as e:
            print(f"[!] Erro em {book_name}: {e}")

    print(f"[+] Refino concluído: {count} livros processados.")

if __name__ == "__main__":
    batch_refine("output/.mineru_cache", "output")
