import pytest
from core.globals.regex_catalog import RegexCatalog

def test_regex_catalog_static_attributes():
    assert RegexCatalog.QUOTE_START.match("“Citação")
    assert RegexCatalog.QUOTE_END.search("fim”.")
    assert RegexCatalog.DEHYPHENATION.search("pala-\n  vra")
    assert RegexCatalog.PARAGRAPH_JOIN.search("palavra\ncontinuada")
    assert RegexCatalog.MD_IMAGE_LINK.search("![](images/test.jpg)")

def test_regex_catalog_footnote_split():
    pattern = RegexCatalog.get_footnote_split_pattern()
    matches = list(pattern.finditer("[1] Referência ao livro de Clemente de Alexandria."))
    assert len(matches) == 1
    assert matches[0].group(1) == "1"

    # Verificar que não quebra versículos bíblicos
    bible_matches = list(pattern.finditer("Romanos 9:11-16"))
    assert len(bible_matches) == 0

def test_regex_catalog_footnote_inject():
    patterns = RegexCatalog.get_footnote_inject_patterns("17")
    assert "stuck_punct" in patterns
    assert "caret" in patterns
    assert "stuck_digit" in patterns
    assert patterns["stuck_punct"].search("conveniente17")
    assert not patterns["stuck_punct"].search("2 Coríntios 9:2")
