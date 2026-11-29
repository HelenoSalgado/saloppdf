import pytest
from lib.quote_converter import QuoteConverter

def test_quote_converter_typographic():
    converter = QuoteConverter()
    text = "Em outro momento, Calvino acrescenta:\n\n“E assim removemos o estigma de absurdo que tentam imprimir neste lugar: — aqueles a quem o Senhor dignou de sua eleição, se receberem o sinal da regeneração e partirem da presente vida antes que cresçam, a esses Ele renova pelo poder de seu Espírito, oculto e incompreensível a nós, como somente Ele antevê ser conveniente17”."
    res = converter.convert(text)
    assert "> E assim removemos" in res
    assert "“E assim" not in res
    assert "conveniente17." in res
    assert "conveniente17”." not in res

def test_quote_converter_with_reference():
    converter = QuoteConverter()
    text = "# Epígrafe\n\n“E, ainda que a consciência nos condene, Deus é maior que nossa consciência e sabe todas as coisas” (1 João 3:20)."
    res = converter.convert(text)
    assert "# Epígrafe\n\n> E, ainda que a consciência nos condene, Deus é maior que nossa consciência e sabe todas as coisas (1 João 3:20)." == res

def test_quote_converter_ascii_duplicated():
    converter = QuoteConverter()
    text = 'Para ilustrar, considere o seguinte:\n\n""Um estudante possui a capacidade latente de tornar-se médico, o que representa um exemplo de potência, pois nele existe a possibilidade real de alcançar essa condição. Quando a madeira é efetivamente convertida em uma cadeira, essa capacidade latente é realizada em ato.""'
    res = converter.convert(text)
    assert "> Um estudante possui" in res
    assert '""' not in res
    assert "realizada em ato." in res
    assert 'ato.""' not in res

def test_quote_converter_preserve_non_quote_paragraphs():
    converter = QuoteConverter()
    # Parágrafo precedente termina com ponto e nota, NÃO com dois pontos
    text = "quanto à essência entre as Pessoas.[^70]\n\n“Mediante esses designativos que denotam distinção”, diz Agostinho, “significa que se referem às relações mútuas, não à própria substância, pela qual são um todo único e indivisível.”\n\nOutro parágrafo normal."
    res = converter.convert(text)
    # NÃO deve converter para > porque o parágrafo anterior não introduziu citação com :
    assert "> Mediante esses designativos" not in res
    assert "“Mediante esses designativos" in res
    assert res == text
