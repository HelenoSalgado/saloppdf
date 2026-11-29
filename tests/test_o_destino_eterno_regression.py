import pytest
from pathlib import Path
from lib.markdown_refiner import MarkdownRefiner

CACHE_AUTO_DIR = Path("output/.mineru_cache/O DESTINO ETERNO DOS BEBÊS QUE MORREM PRECOCEMENTE E DAS PESSOAS COM DEFICIÊNCIA INTELECTUAL SEVERA/auto")

@pytest.mark.skipif(not CACHE_AUTO_DIR.exists(), reason="Cache local do MinerU ausente neste ambiente")
def test_o_destino_eterno_regression(tmp_path):
    """
    Teste de regressão usando o cache já gerado pelo Mineru para o arquivo:
    'O DESTINO ETERNO DOS BEBÊS QUE MORREM PRECOCEMENTE E DAS PESSOAS COM DEFICIÊNCIA INTELECTUAL SEVERA.md'.
    
    Verifica:
    1. A junção de parágrafos quebrados por coluna/página no Mineru (ex: 'Salmos 8:2).').
    2. A extração da Nota 1 contendo URL/DOI (sem ser descartada como lixo).
    3. A separação e extração de notas originalmente agrupadas (ex: 2 e 3; 11 e 12; 15 a 17; 29 a 31; 32 e 33).
    4. O reconhecimento de âncoras no texto principal mesmo com formatação sobrescrita proveniente do LaTeX.
    """
    assert CACHE_AUTO_DIR.exists(), f"Diretório de cache não encontrado em: {CACHE_AUTO_DIR}"
    
    refiner = MarkdownRefiner(output_dir=tmp_path)
    book_name = "O DESTINO ETERNO DOS BEBÊS QUE MORREM PRECOCEMENTE E DAS PESSOAS COM DEFICIÊNCIA INTELECTUAL SEVERA"
    
    md_text, _, _ = refiner.refine(book_name, CACHE_AUTO_DIR)
    
    # 1. Verificar junção de parágrafos quebrados
    # Antes, 'Salmos' e '8:2).' ficavam em parágrafos separados com \n\n no meio
    assert "Salmos 8:2)." in md_text, "Falha ao unir parágrafo quebrado entre 'Salmos' e '8:2).'"
    
    # 2. Verificar não-descarte da Nota 1 (link DOI)
    assert "[^1]" in md_text, "A âncora da Nota 1 não foi injetada no texto principal"
    assert "[^1]: https://doi.org/10.5281/zenodo.21684711" in md_text, "A Nota 1 com link DOI foi incorretamente descartada como lixo"
    
    # 3. Verificar notas que no JSON do Mineru vieram coladas em um único bloco 'discarded'
    # Notas 2 e 3
    assert "[^2]" in md_text, "A âncora da Nota 2 não foi injetada"
    assert "[^3]" in md_text, "A âncora da Nota 3 não foi injetada"
    assert "[^2]: Todas as referências bíblicas" in md_text, "Conteúdo da Nota 2 ausente ou mal extraído"
    assert "[^3]: O termo “latente”" in md_text or "[^3]: ~ O ~ termo “latente”" in md_text, "Conteúdo da Nota 3 ausente ou mal extraído"
    
    # Notas 15, 16 e 17 (vinham agrupadas num só bloco)
    assert "[^15]" in md_text and "[^16]" in md_text and "[^17]" in md_text, "Notas 15, 16 e 17 não foram desmembradas adequadamente"
    
    # Notas 29, 30 e 31 (vinham agrupadas num só bloco)
    assert "[^29]" in md_text and "[^30]" in md_text and "[^31]" in md_text, "Notas 29, 30 e 31 não foram desmembradas adequadamente"
    
    # Notas 32 e 33
    assert "[^32]" in md_text and "[^33]" in md_text, "Notas 32 e 33 não foram desmembradas adequadamente"
    
    # 4. Verificar proteção contra falso-positivo com livros bíblicos numerados (ex: 2 Coríntios)
    assert "2 Coríntios 9:2" in md_text, "Regressão perigosa: '2 Coríntios 9:2' foi alterado ou desmembrado no texto principal!"
    assert "[^2] Coríntios" not in md_text, "Regressão perigosa: O número '2' do livro '2 Coríntios' foi indevidamente substituído por uma chamada de nota de rodapé!"

    # 5. Verificar ausência de colchetes duplos ([[^N]]) e formatação correta de referências bíblicas coladas em nota (ex: Gálatas 3:24)
    assert "[[^" not in md_text, "Regressão: Encontrados colchetes duplos [[^ no texto gerado!"
    assert "Gálatas 3: 2 4" not in md_text and "[^2] 3" not in md_text, "Regressão: Referência 'Gálatas 3:24' apareceu quebrada por espaços ou substituição indevida!"

    # 6. Verificar integridade da Nota 6 (que não seja truncada em Romanos 9:11)
    assert "[^6]" in md_text, "Nota 6 não foi extraída"
    assert "rebelião, imoralidade e profanidade" in md_text, "Regressão: A Nota 6 foi truncada em Romanos 9:11 e perdeu seu texto final!"

    # 7. Verificar quantidade expressiva de notas recuperadas (mínimo de 34 notas extraídas de 35)
    extracted_count = md_text.count("[^") // 2  # Cada nota tem [^N] no texto e [^N]: no rodapé
    assert extracted_count >= 34, f"Esperado pelo menos 34 notas extraídas, mas foram encontradas cerca de {extracted_count}"

    # 8. Verificar conversão de parágrafos de citação para Markdown em bloco (> ) precedidos por dois pontos
    assert "> E assim removemos o estigma de absurdo" in md_text, "Falha na conversão para citação Markdown (> E assim removemos...)"
    assert "“E assim removemos o estigma" not in md_text, "Aspas redundantes não foram removidas do início da citação Markdown"
    assert "conveniente[^17]." in md_text, "Aspas de fechamento redundantes no fim da citação não foram removidas adequadamente"
    # Parágrafo narrativo iniciado com aspas sem precedência de ':' mantém suas aspas originais
    assert "“Os calvinistas, naturalmente, afirmam" in md_text, "Parágrafo sem precedência de dois pontos deve manter suas aspas intactas no texto corrido"
    assert "na Cruz[^8]”." in md_text, "Aspas originais do parágrafo narrativo devem ser preservadas"
