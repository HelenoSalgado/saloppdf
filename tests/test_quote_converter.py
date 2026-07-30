import pytest
from lib.quote_converter import QuoteConverter

def test_quote_converter_typographic():
    converter = QuoteConverter()
    text = "“E assim removemos o estigma de absurdo que tentam imprimir neste lugar: — aqueles a quem o Senhor dignou de sua eleição, se receberem o sinal da regeneração e partirem da presente vida antes que cresçam, a esses Ele renova pelo poder de seu Espírito, oculto e incompreensível a nós, como somente Ele antevê ser conveniente17”."
    res = converter.convert(text)
    assert res.startswith("> E assim removemos")
    assert "“E assim" not in res
    assert "conveniente17." in res
    assert "conveniente17”." not in res

def test_quote_converter_with_reference():
    converter = QuoteConverter()
    text = "“E, ainda que a consciência nos condene, Deus é maior que nossa consciência e sabe todas as coisas” (1 João 3:20)."
    res = converter.convert(text)
    assert res == "> E, ainda que a consciência nos condene, Deus é maior que nossa consciência e sabe todas as coisas (1 João 3:20)."

def test_quote_converter_ascii_duplicated():
    converter = QuoteConverter()
    text = '""Um estudante possui a capacidade latente de tornar-se médico, o que representa um exemplo de potência, pois nele existe a possibilidade real de alcançar essa condição. Quando a madeira é efetivamente convertida em uma cadeira, essa capacidade latente é realizada em ato.""'
    res = converter.convert(text)
    assert res.startswith("> Um estudante possui")
    assert '""' not in res
    assert "realizada em ato." in res
    assert 'ato.""' not in res

def test_quote_converter_preserve_non_quote_paragraphs():
    converter = QuoteConverter()
    text = "Este é um parágrafo normal que não é citação.\n\n“Esta é uma citação”.\n\nOutro parágrafo normal."
    res = converter.convert(text)
    expected = "Este é um parágrafo normal que não é citação.\n\n> Esta é uma citação.\n\nOutro parágrafo normal."
    assert res == expected
