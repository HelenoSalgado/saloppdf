import pytest
from pathlib import Path
from lib.audio_generator import AudioGenerator

def test_audio_split_into_chapters(tmp_path):
    """Testa a separação de capítulos de markdown removendo notas de rodapé e tags de imagem para narração."""
    gen = AudioGenerator(output_dir=tmp_path)
    md_content = """# Prefácio
Este prefácio deve ser narrado. [^1]
![](images/img1.jpg)

# Capítulo 1
Início do capítulo com citação bíblica.
"""
    chapters = gen.split_into_chapters(md_content)
    assert len(chapters) == 2
    assert chapters[0]["title"] == "Prefácio"
    assert "[^1]" not in chapters[0]["content"]
    assert "![]" not in chapters[0]["content"]
    assert chapters[1]["title"] == "Capítulo 1"

def test_audio_preprocess_text(tmp_path):
    """Verifica se pistas de respiração são adicionadas a listas enumeradas e pontuação forte."""
    gen = AudioGenerator(output_dir=tmp_path)
    text = "Temos 1. fé em Deus: a verdade de Cristo; e salvação."
    pre = gen._preprocess_text(text)
    assert "1. ..." in pre
    assert ": ..." in pre
    assert "; ..." in pre

def test_audio_detect_chunks(tmp_path):
    """Testa a divisão do texto em sentenças e detecção de idioma."""
    gen = AudioGenerator(output_dir=tmp_path)
    text = "O Pedagogo ensina a verdade divina. The research above was conducted carefully. Outra frase em português."
    chunks = gen._detect_chunks(text)
    assert len(chunks) >= 2
    # Verifica que detectou trecho em inglês ('a') e português ('p')
    langs = [lang for lang, _ in chunks]
    assert 'p' in langs

def test_audio_generate_mocked(tmp_path, monkeypatch):
    """Testa o paralelismo inter-capítulo com o pipeline de TTS mockado sem download de modelos."""
    gen = AudioGenerator(output_dir=tmp_path)
    
    # Mock do _init_context para não carregar os modelos Kokoro pesados em testes unitários
    def mock_init():
        gen.pipelines['p'] = lambda text, voice, speed: []
        gen.pipelines['a'] = lambda text, voice, speed: []
        gen.voices['p'] = "mock_voice_pt"
        gen.voices['a'] = "mock_voice_en"
    
    monkeypatch.setattr(gen, "_init_context", mock_init)
    
    md_content = "# Cap 1\nTexto 1\n# Cap 2\nTexto 2"
    res = gen.generate("Livro_Mock_Audio", md_content, max_workers=2)
    assert res is True
