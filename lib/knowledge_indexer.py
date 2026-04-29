import os
import json
import pickle
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

class KnowledgeIndexer:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir).absolute()
        self.json_dir = self.output_dir / "json"
        self.kb_dir = self.output_dir / "knowledge_base"
        self.kb_dir.mkdir(parents=True, exist_ok=True)
        
        # Modelo de Embeddings Multilingue robusto
        self._model = None
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=1500,  # Aumentado para o Falcon-Edge
            chunk_overlap=300, # Proporcionalmente aumentado
            separators=["\n# ", "\n## ", "\n### ", "\n\n", "\n", " ", ""]
        )

    @property
    def model(self):
        if self._model is None:
            print("[*] [AI] Inicializando modelo de embeddings (Multilingual)...")
            self._model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        return self._model

    def _enrich_chunks(self, chunks, book_name):
        """Adiciona o nome do livro e tenta identificar o contexto de cabeçalho para cada chunk."""
        enriched = []
        current_header = "Geral"
        
        for chunk in chunks:
            # Tenta encontrar o último cabeçalho no chunk para atualizar o contexto
            headers = [line for line in chunk.split('\n') if line.startswith('#')]
            if headers:
                current_header = headers[-1].replace('#', '').strip()
            
            prefix = f"[Livro: {book_name.replace('_', ' ')} | Contexto: {current_header}]\n"
            enriched.append(prefix + chunk)
        return enriched

    def index(self, book_name):
        json_file = self.json_dir / f"{book_name}.json"
        if not json_file.exists(): return False

        kb_path = self.kb_dir / f"{book_name}.index"
        meta_path = self.kb_dir / f"{book_name}.meta"
        
        # Otimização: Só re-indexa se o JSON for mais novo que o índice
        if kb_path.exists() and kb_path.stat().st_mtime > json_file.stat().st_mtime:
            return True

        print(f"[*] [AI] Indexando conhecimento de: {book_name}...")
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        content = data.get("content", "")
        footnotes = data.get("footnotes", {})
        
        # Quebra em blocos semânticos e enriquece
        raw_chunks = self.splitter.split_text(content)
        chunks = self._enrich_chunks(raw_chunks, book_name)
        
        # Adiciona notas de rodapé como fatos independentes
        for num, text in footnotes.items():
            chunks.append(f"[Livro: {book_name} | Nota de Rodapé {num}]: {text}")

        # Gera vetores
        embeddings = self.model.encode(chunks, show_progress_bar=False)
        
        # Cria e salva o índice FAISS
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(np.array(embeddings).astype('float32'))
        
        faiss.write_index(index, str(kb_path))
        with open(meta_path, 'wb') as f:
            pickle.dump(chunks, f)
            
        return True
