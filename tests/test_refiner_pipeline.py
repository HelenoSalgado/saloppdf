import json
from pathlib import Path
from lib.footnote_extractor import FootnoteExtractor
from lib.latex_converter import LatexConverter
from lib.text_normalizer import TextNormalizer
from lib.markdown_refiner import MarkdownRefiner

def test_footnote_extractor_stuck_numbers():
    """Testa se números de notas colados na pontuação (ex: palavra1) são extraídos e convertidos para [^1]."""
    extractor = FootnoteExtractor()
    main_text = "O Pedagogo ensina a verdade divina1 com clareza."
    raw_notes = ["[1] Referência ao livro de Clemente de Alexandria."]
    
    refined, footnotes = extractor.process(main_text, raw_notes)
    assert "[^1]" in refined
    assert "divina[^1]" in refined
    assert "1" in footnotes
    assert "Clemente de Alexandria" in footnotes["1"]

def test_footnote_reverse_anchor():
    """Garante que blocos descartados irrelevantes são ignorados quando não há âncora no texto principal."""
    extractor = FootnoteExtractor()
    main_text = "Texto limpo sem nenhuma âncora de nota de rodapé."
    raw_notes = [
        "www.irse.com.br - Instituto Reformado",
        "[99] Nota sem correspondente no corpo do texto."
    ]
    
    refined, footnotes = extractor.process(main_text, raw_notes)
    assert "99" not in footnotes
    assert len(footnotes) == 0

def test_latex_converter_symbols():
    """Testa a conversão de símbolos LaTeX e limpeza de comandos matemáticos."""
    converter = LatexConverter()
    text = r"A fórmula \alpha \to \beta \equiv \gamma e o limite \infty."
    cleaned = converter.convert(text)
    assert "α → β ≡ γ" in cleaned
    assert "∞" in cleaned

def test_text_normalizer_biblical():
    """Testa a normalização de referências bíblicas e termos teológicos."""
    normalizer = TextNormalizer()
    text = "Conforme lido em R m ~ 1 5 . 4 sobre a inerrância e o SEÑHOR."
    normalized = normalizer.normalize(text)
    assert "Rm 15.4" in normalized
    assert "inerrância" in normalized
    assert "SENHOR" in normalized

def test_markdown_refiner_full(tmp_path):
    """Testa o refino ponta a ponta do MarkdownRefiner combinando LaTeX, normalizador e notas."""
    output_dir = tmp_path / "out"
    refiner = MarkdownRefiner(output_dir=output_dir)
    
    # Criar um diretório simulado de saída do MinerU
    mineru_dir = tmp_path / "mineru_auto"
    mineru_dir.mkdir()
    md_file = mineru_dir / "livro.md"
    md_content = "# Teologia\n\nO SEÑHOR revelou sua Palavra1 em R m ~ 1 5 . 4 com \\alpha \\to \\omega."
    md_file.write_text(md_content, encoding="utf-8")
    
    # Criar arquivo json com nota descartada no diretório do MinerU
    json_file = mineru_dir / "livro_content_list.json"
    json_file.parent.mkdir(parents=True, exist_ok=True)
    json_file.write_text(json.dumps([
        {"type": "discarded", "text": "[1] Ver comentário sobre Romanos."}
    ]), encoding="utf-8")
    
    md_res, img_hashes, img_map = refiner.refine("livro", mineru_dir)
    
    assert "SENHOR" in md_res
    assert "Rm 15.4" in md_res
    assert "α → ω" in md_res
    assert "[^1]" in md_res
    assert "[^1]: Ver comentário sobre Romanos." in md_res
