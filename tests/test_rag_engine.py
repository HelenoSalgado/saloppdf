import json
import pickle
import pytest
from pathlib import Path
import numpy as np
from lib.knowledge_indexer import KnowledgeIndexer
from lib.query_engine import QueryEngine

def test_knowledge_indexer_enrichment(tmp_path):
    """Testa o enriquecimento contextual dos fragmentos de texto antes da indexação no FAISS."""
    indexer = KnowledgeIndexer(output_dir=tmp_path)
    chunks = [
        "# Teologia Sistemática",
        "A doutrina da salvação pela graça é central na teologia reformada."
    ]
    enriched = indexer._enrich_chunks(chunks, "Teologia_Reformada_Vol_01")
    assert len(enriched) == 2
    assert "[Livro: Teologia Reformada Vol 01" in enriched[1]
    assert "Contexto: Teologia Sistemática" in enriched[1]

def test_knowledge_indexer_and_query_engine_mocked(tmp_path, monkeypatch):
    """Testa a criação de índices FAISS e a consolidação no QueryEngine com embeddings mockados."""
    output_dir = tmp_path / "rag_out"
    json_dir = output_dir / "json"
    json_dir.mkdir(parents=True)
    
    book_name = "Livro_Teste_RAG"
    json_file = json_dir / f"{book_name}.json"
    json_file.write_text(json.dumps({
        "title": book_name,
        "content": "# Capítulo 1\nA providência divina sustenta toda a criação.\n",
        "footnotes": {"1": "Ver teologia da aliança."}
    }), encoding="utf-8")
    
    indexer = KnowledgeIndexer(output_dir=output_dir)
    
    # Mock do modelo de embedding para retornar vetores numpy determinísticos e rápidos de tamanho 384
    class MockModel:
        def encode(self, texts, show_progress_bar=False):
            return np.ones((len(texts), 384), dtype=np.float32)
            
    monkeypatch.setattr(KnowledgeIndexer, "model", property(lambda self: MockModel()))
    
    success = indexer.index(book_name)
    assert success is True
    assert (output_dir / "knowledge_base" / f"{book_name}.index").exists()
    assert (output_dir / "knowledge_base" / f"{book_name}.meta").exists()

    # Agora testamos a busca com QueryEngine mockado
    monkeypatch.setattr(QueryEngine, "model", property(lambda self: MockModel()))
    engine = QueryEngine(output_dir)
    results = engine.search("providência divina", top_k=2)
    assert isinstance(results, list)
    if results:
        assert results[0]["book"] == book_name
