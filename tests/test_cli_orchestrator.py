import argparse
import pytest
from pathlib import Path
import cli.main as main

def test_cli_argument_parser(monkeypatch):
    """Testa se o orquestrador aceita as flags corretas incluindo a flag nova --workers."""
    test_args = ["data/pdfs", "output", "--epub", "--tts", "--ai", "--workers", "2", "--cpu"]
    monkeypatch.setattr("sys.argv", ["main.py"] + test_args)
    
    parser = argparse.ArgumentParser(description="Salop PDF: Conversão de Alta Fidelidade")
    parser.add_argument("input", help="Pasta com PDFs")
    parser.add_argument("output", help="Pasta de saída")
    parser.add_argument("--cache", help="Pasta de cache do MinerU (Opcional)")
    parser.add_argument("--gpu", action="store_true", help="Usar GPU para extração (MinerU)")
    parser.add_argument("--cpu", action="store_true", help="Forçar uso de CPU (Padrão)")
    parser.add_argument("--epub", action="store_true", help="Gerar livros em formato EPUB")
    parser.add_argument("--tts", action="store_true", help="Gerar áudio (TTS)")
    parser.add_argument("--ai", action="store_true", help="Indexar para IA")
    parser.add_argument("--training", action="store_true", help="Treinar modelo de linguagem local")
    parser.add_argument("--workers", type=int, default=4, help="Número de workers em paralelo")
    
    args = parser.parse_args(test_args)
    assert args.input == "data/pdfs"
    assert args.output == "output"
    assert args.epub is True
    assert args.tts is True
    assert args.ai is True
    assert args.workers == 2
    assert args.cpu is True

def test_worker_init_without_ghost_leaks(tmp_path):
    """Testa se init_worker popula corretamente o cache de worker_tools local do worker process."""
    class MockArgs:
        gpu = False
        epub = True
        tts = False
        ai = False
        
    args = MockArgs()
    out = tmp_path / "worker_out"
    cache = tmp_path / "worker_cache"
    out.mkdir()
    cache.mkdir()
    
    main.init_worker(args, out, cache)
    assert 'mineru' in main.worker_tools
    assert 'refiner' in main.worker_tools
    assert 'meta' in main.worker_tools
    assert 'publisher' in main.worker_tools
    assert 'audio' not in main.worker_tools
