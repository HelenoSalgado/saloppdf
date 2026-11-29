import re
from core.globals.regex_catalog import RegexCatalog

class QuoteConverter:
    """
    Componente responsável por converter parágrafos/blocos de citação que iniciam com aspas
    (sejam aspas tipográficas oficiais “/« ou artefatos de OCR como "", ", "“, etc.)
    para o formato Markdown de citação em bloco ('> ...'), removendo as aspas externas
    redundantes de abertura e de fechamento sem alterar citações internas.
    """
    # Detecta aspas de fechamento intermediárias seguidas de narrativa e nova aspa (citações fragmentadas em linha)
    INTERPOLATED_QUOTES = re.compile(r'[”"»]\s*[,—–-][^“”"»«\n]+[“"«]')

    def __init__(self):
        self.start_pattern = RegexCatalog.QUOTE_START
        self.end_pattern = RegexCatalog.QUOTE_END
        self.interpolated_quotes = self.INTERPOLATED_QUOTES

    def is_block_quote(self, paragraph: str, prev_paragraph: str) -> bool:
        """
        Determina matematicamente se o parágrafo é um bloco autônomo de citação (>):
        1. Deve iniciar com aspas (^[“"«]).
        2. Deve encerrar com aspas (ou pontuação/referência imediatamente após as aspas finais),
           sem que haja texto narrativo posterior no mesmo parágrafo.
        3. Não pode conter pares intermediários de aspas interpolados com narrativa (ex: '", diz ..., "').
        4. O parágrafo precedente deve introduzir a citação com dois pontos (:) ou ser uma epígrafe/cabeçalho.
        """
        p_strip = paragraph.strip()
        if not self.start_pattern.match(p_strip):
            return False

        # Verifica se o parágrafo fecha as aspas estritamente no final
        # Ex: "Texto citado." ou "Texto citado" (Ref). ou "Texto citado[^1]." ou "Texto citado"[^1].
        ends_with_quote = bool(
            re.search(
                r'(?:\[\^[^\]]+\]|\s*\([^\)]+\)|\s*\[[^\]]+\])*[”"»](?:\s*\[\^[^\]]+\]|\s*\([^\)]+\)|\s*\[[^\]]+\])*[\.\?!]?\s*$',
                p_strip
            )
        )
        if not ends_with_quote:
            return False

        # Se houver aspas de fechamento no meio seguidas de narrativa e nova aspa (citações fragmentadas em linha)
        if self.INTERPOLATED_QUOTES.search(p_strip):
            return False

        if not prev_paragraph:
            return True

        prev_strip = prev_paragraph.strip()
        # Precedido por dois pontos no parágrafo anterior
        if re.search(r':\s*(?:—|--|-)?\s*(?:\[\^\d+\])?\s*$', prev_strip):
            return True
        # Epígrafe após cabeçalho ou metadados de abertura
        if prev_strip.startswith('#') or re.match(r'^(?:Keywords|Palavras-chave|Abstract|Resumo)\b', prev_strip, re.IGNORECASE):
            return True

        return False

    def convert(self, text: str) -> str:
        if not text:
            return ""

        paragraphs = text.split('\n\n')
        converted_paragraphs = []

        for i, p in enumerate(paragraphs):
            p_strip = p.strip()
            if not p_strip:
                converted_paragraphs.append(p)
                continue

            prev_p = paragraphs[i - 1] if i > 0 else ""

            # Converte em bloco (>) somente se for um bloco de citação autônomo e integral
            if self.is_block_quote(p_strip, prev_p):
                # Remove as aspas do início da citação
                clean_p = self.start_pattern.sub('', p_strip)

                # Remove as aspas de fechamento externas no fim do bloco
                clean_p = self.end_pattern.sub(r'\1', clean_p)

                # Aplica o prefixo de citação Markdown ('> ') a cada linha do parágrafo
                lines = clean_p.split('\n')
                bq_lines = [f"> {line}" if not line.startswith('> ') else line for line in lines]
                converted_paragraphs.append('\n'.join(bq_lines))
            else:
                # Mantém citações em linha e texto corrido com aspas originais intactas
                converted_paragraphs.append(p)

        return '\n\n'.join(converted_paragraphs)
