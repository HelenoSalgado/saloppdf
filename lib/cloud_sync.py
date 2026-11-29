import os
import json
import requests
import re
from pathlib import Path

class CloudSync:
    def __init__(self, output_dir, worker_url):
        self.output_dir = Path(output_dir).absolute()
        self.md_dir = self.output_dir / "markdown"
        self.meta_dir = self.output_dir / "metadata"
        self.worker_url = worker_url.rstrip('/') + "/ingest"

    def _split_semantically(self, content):
        """Divide o markdown em blocos baseados em cabeçalhos."""
        # Divide por # ou ## (Mantendo o cabeçalho no bloco)
        chunks = re.split(r'(?=\n#{1,2}\s)', content)
        return [c.strip() for c in chunks if len(c.strip()) > 150]

    def sync_book(self, book_id):
        md_file = self.md_dir / f"{book_id}.md"
        meta_file = self.meta_dir / f"{book_id}.json"
        
        if not md_file.exists(): 
            print(f"[!] Erro: {book_id}.md não encontrado.")
            return

        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        title = book_id
        if meta_file.exists():
            with open(meta_file, 'r', encoding='utf-8') as f:
                title = json.load(f).get('title', book_id)

        print(f"[*] Processando: {title} ({book_id})")
        
        raw_chunks = self._split_semantically(content)
        vectors_to_upload = []

        for i, chunk in enumerate(raw_chunks):
            # Limpeza básica de redundâncias
            clean_text = " ".join(chunk.split())
            
            vectors_to_upload.append({
                "id": f"{book_id}_{i}",
                "metadata": {
                    "book_id": book_id,
                    "book": title,
                    "text": clean_text[:1200] # Limite para qualidade e Cloudflare
                }
            })

        # Upload em lotes de 10 para o Worker
        print(f"[*] Enviando {len(vectors_to_upload)} vetores para Cloudflare...")
        res = requests.post(self.worker_url, json=vectors_to_upload)
        if res.status_code == 200:
            print(f"[+] Sincronizado: {book_id} ({res.json().get('inserted')} inseridos)")
        else:
            print(f"[!] Erro no upload: {res.text}")

if __name__ == "__main__":
    WORKER_URL = os.getenv("CLOUDFLARE_WORKER_URL", "").strip()
    if not WORKER_URL:
        raise SystemExit("Defina CLOUDFLARE_WORKER_URL antes de executar a sincronizacao.")
    syncer = CloudSync("output", WORKER_URL)

    # Podemos rodar para todos os MDs encontrados
    for md in Path("output/markdown").glob("*.md"):
        syncer.sync_book(md.stem)
