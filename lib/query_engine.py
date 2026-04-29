import pickle
import faiss
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer
import time

class QueryEngine:
    def __init__(self, output_dir):
        self.kb_dir = Path(output_dir).absolute() / "knowledge_base"
        self.unified_index_path = self.kb_dir / "unified.index"
        self.unified_meta_path = self.kb_dir / "unified.meta"
        self._model = None
        self.unified_index = None
        self.meta_store = [] # Lista de (book, text)
        
        # Carrega o modelo de embeddings imediatamente para evitar latência na primeira busca
        self._load_model()
        
        # Carrega tudo na inicialização para buscas instantâneas
        if self.kb_dir.exists():
            self._load_or_merge_indices()

    def _load_model(self):
        """Pré-carrega o modelo de embeddings."""
        if self._model is None:
            start_time = time.time()
            print("[*] [AI] Carregando modelo de embeddings (Multilingual)...")
            # Usa CPU explicitamente se não houver GPU para evitar overhead de detecção
            self._model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            print(f"[+] [AI] Modelo carregado em {time.time() - start_time:.2f}s")

    @property
    def model(self):
        if self._model is None:
            self._load_model()
        return self._model

    def _load_or_merge_indices(self):
        """Carrega o índice unificado ou cria um novo se necessário."""
        index_files = list(self.kb_dir.glob("*.index"))
        # Remove o próprio unified.index da lista para comparação
        index_files = [f for f in index_files if f.name != "unified.index"]
        
        needs_merge = False
        if not self.unified_index_path.exists() or not self.unified_meta_path.exists():
            needs_merge = True
        else:
            # Verifica se algum índice individual é mais recente que o unificado
            unified_mtime = self.unified_index_path.stat().st_mtime
            for f in index_files:
                if f.stat().st_mtime > unified_mtime:
                    needs_merge = True
                    break
        
        if needs_merge:
            self._merge_all_indices(index_files)
        else:
            self._load_unified_index()

    def _load_unified_index(self):
        """Carrega o índice unificado e metadados direto do disco."""
        try:
            start_time = time.time()
            print(f"[*] [AI] Carregando índice unificado ({self.unified_index_path.name})...")
            self.unified_index = faiss.read_index(str(self.unified_index_path))
            with open(self.unified_meta_path, 'rb') as f:
                self.meta_store = pickle.load(f)
            print(f"[+] [AI] Busca unificada pronta ({len(self.meta_store)} fragmentos) em {time.time() - start_time:.2f}s")
        except Exception as e:
            print(f"[!] Erro ao carregar índice unificado: {e}. Tentando merge...")
            self._merge_all_indices(list(self.kb_dir.glob("*.index")))

    def _merge_all_indices(self, index_files):
        """Concatena todos os índices FAISS em um único arquivo unificado."""
        print(f"[*] [AI] Consolidando {len(index_files)} livros em um índice mestre...")
        start_time = time.time()
        
        all_embeddings = []
        self.meta_store = []
        
        for index_file in index_files:
            book_name = index_file.stem
            if book_name == "unified": continue
            
            meta_path = self.kb_dir / f"{book_name}.meta"
            if not meta_path.exists(): continue
            
            try:
                idx = faiss.read_index(str(index_file))
                n_total = idx.ntotal
                # Extração eficiente de vetores brutos
                vectors = faiss.rev_swig_ptr(idx.get_xb(), n_total * idx.d).reshape(n_total, idx.d)
                all_embeddings.append(vectors.copy())
                
                with open(meta_path, 'rb') as f:
                    chunks = pickle.load(f)
                    for chunk in chunks:
                        self.meta_store.append({"book": book_name, "text": chunk})
            except Exception as e:
                print(f"[!] Erro ao processar {book_name} durante merge: {e}")

        if all_embeddings:
            total_vectors = np.vstack(all_embeddings).astype('float32')
            dimension = total_vectors.shape[1]
            
            # Cria o índice unificado (FlatL2 para precisão máxima e velocidade em 12k vetores)
            self.unified_index = faiss.IndexFlatL2(dimension)
            self.unified_index.add(total_vectors)
            
            # Salva para o disco
            faiss.write_index(self.unified_index, str(self.unified_index_path))
            with open(self.unified_meta_path, 'wb') as f:
                pickle.dump(self.meta_store, f)
                
            print(f"[+] [AI] Novo índice unificado criado em {time.time() - start_time:.2f}s")

    def search(self, question, top_k=5):
        """Busca otimizada no índice unificado em memória."""
        if self.unified_index is None:
            return []

        # O modelo já está carregado
        q_embedding = self.model.encode([question], show_progress_bar=False).astype('float32')
        
        # Busca FAISS
        distances, indices = self.unified_index.search(q_embedding, top_k)
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1 and idx < len(self.meta_store):
                meta = self.meta_store[idx]
                results.append({
                    "book": meta['book'],
                    "text": meta['text'],
                    "score": float(dist)
                })

        # Ordenação por score (já vem ordenada pelo FAISS FlatL2)
        return results
