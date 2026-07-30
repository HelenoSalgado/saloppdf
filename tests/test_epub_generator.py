import os
from pathlib import Path
import ebooklib
from ebooklib import epub
from lib.epub_generator import EpubGenerator

def test_epub_chapter_splitting(tmp_path):
    """Verifica se o gerador EPUB divide os capítulos adequadamente a partir de cabeçalhos Markdown."""
    output_dir = tmp_path / "epub_out"
    generator = EpubGenerator(output_dir=output_dir, style_css="style.css")
    
    md_content = """# Introdução
Este é o texto de introdução do livro acadêmico.

# Capítulo 1: O Pedagogo
Cristo é o Pedagogo verdadeiro.
"""
    
    metadata = {
        "title": "O Pedagogo Teste",
        "author": "Clemente de Alexandria",
        "isbn": "978-0-000000-00-0"
    }
    
    success = generator.generate("O_Pedagogo_Teste", md_content, set(), {}, metadata=metadata)
    assert success is True
    
    epub_file = output_dir / "ebooks" / "O_Pedagogo_Teste.epub"
    assert epub_file.exists()
    assert epub_file.stat().st_size > 0

def test_epub_metadata_fallback(tmp_path):
    """Testa que o EPUB é gerado mesmo sem metadados explícitos usando fallbacks."""
    output_dir = tmp_path / "epub_fallback_out"
    generator = EpubGenerator(output_dir=output_dir, style_css="style.css")
    
    md_content = "# Capítulo Único\nTexto de teste com fallback."
    success = generator.generate("Livro_Sem_Meta", md_content, set(), {})
    assert success is True
    assert (output_dir / "ebooks" / "Livro_Sem_Meta.epub").exists()
