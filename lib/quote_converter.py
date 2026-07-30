import re

class QuoteConverter:
    """
    Componente responsável por converter parágrafos/blocos de citação que iniciam com aspas
    (sejam aspas tipográficas oficiais “/« ou artefatos de OCR como "", ", "“, etc.)
    para o formato Markdown de citação em bloco ('> ...'), removendo as aspas externas
    redundantes de abertura e de fechamento sem alterar citações internas.
    """
    def __init__(self):
        # Detecta parágrafo iniciando com uma ou mais aspas (curva, reta, angular, simples ou duplicadas)
        self.start_pattern = re.compile(r'^[“"«]+\s*')
        # Detecta aspas de fechamento externas no fim do parágrafo, precedendo pontuação final,
        # nota de rodapé ou referência bíblica no fim do bloco
        self.end_pattern = re.compile(r'[”"»]+(\s*(?:[\.\)\]!?]|\[\^|\(|$))')

    def convert(self, text):
        if not text:
            return ""
            
        paragraphs = text.split('\n\n')
        converted_paragraphs = []
        
        for p in paragraphs:
            p_strip = p.strip()
            if not p_strip:
                converted_paragraphs.append(p)
                continue
                
            if self.start_pattern.match(p_strip):
                # Remove as aspas do início da citação
                clean_p = self.start_pattern.sub('', p_strip)
                
                # Remove as aspas de fechamento da citação principal (perto do final do parágrafo)
                # Para evitar remover aspas internas no meio de sentenças, aplicamos a remoção
                # da aspa de fechamento externa na parte final do bloco.
                if len(clean_p) > 50:
                    prefix_part = clean_p[:-100]
                    suffix_part = clean_p[-100:]
                    suffix_cleaned = self.end_pattern.sub(r'\1', suffix_part)
                    clean_p = prefix_part + suffix_cleaned
                else:
                    clean_p = self.end_pattern.sub(r'\1', clean_p)
                
                # Aplica o prefixo de citação Markdown ('> ') a cada linha do parágrafo
                lines = clean_p.split('\n')
                bq_lines = [f"> {line}" if not line.startswith('> ') else line for line in lines]
                converted_paragraphs.append('\n'.join(bq_lines))
            else:
                converted_paragraphs.append(p)
                
        return '\n\n'.join(converted_paragraphs)
