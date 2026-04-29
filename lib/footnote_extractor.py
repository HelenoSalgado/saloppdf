import re

class FootnoteExtractor:
    def __init__(self):
        # Regex para achar números colados ou quase colados (palavra1 ou palavra 1)
        # Precedente: Letras (latino/grego) ou pontuação de fechamento
        # Lookahead: Não pode ser seguido de ':' ou outros dígitos (evita 22:46)
        self.stuck_num_pattern = re.compile(r'([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'])\s?(\d+)(?![:\d])\b')
        
        # Regex para detectar início de nota em blocos de texto: "1. Texto" ou "1 Texto" ou "[1] Texto"
        self.note_start_pattern = re.compile(r'^\[?(\d+)\]?[\.\s]+(.*)', re.DOTALL)

    def is_garbage(self, text):
        """Identifica blocos descartados que não são notas (branding, URLs, rodapés de página)."""
        garbage_patterns = [
            r'www\.', r'\.com', r'http', r'@', 
            r'INSTITUTO REFORMADO', r'santoevangelho',
            r'\$\\textcircled\{\d+\}\$', # Marcadores de página circulares
            r'^\d+\s*$' # Apenas número de página
        ]
        for pattern in garbage_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def extract_and_split(self, main_text, raw_blocks):
        """
        Lógica de BUSCA REVERSA: 
        1. Identifica números potenciais no corpo (âncoras).
        2. Busca esses números nos blocos descartados.
        """
        # 1. Identifica todas as âncoras potenciais no corpo do texto
        anchors = set(m.group(2) for m in self.stuck_num_pattern.finditer(main_text))
        
        extracted = {}
        last_num = None
        
        for block in raw_blocks:
            text = block.strip()
            if not text or self.is_garbage(text): 
                last_num = None
                continue
            
            # Tenta encontrar início de nota (ex: "1. " ou "1 " ou "[1]")
            match_start = self.note_start_pattern.match(text)
            
            if match_start:
                num = match_start.group(1)
                content = match_start.group(2).strip()
                
                # SÓ ACEITA SE HOUVER ÂNCORA NO TEXTO (Busca Reversa)
                if num in anchors:
                    extracted[num] = content
                    last_num = num
                else:
                    last_num = None 
            
            elif last_num and last_num in extracted:
                # CONTINUIDADE: Se houver texto sem número novo, anexa ao anterior
                extracted[last_num] += " " + text

        # Limpeza final de artefatos de quebra
        for num in extracted:
            extracted[num] = extracted[num].replace("↩", "").strip()
            
        return extracted

    def inject_references(self, text, footnotes):
        """
        Substitui 'palavra1' por 'palavra[^1]' apenas se a nota existir.
        """
        # Ordenamos do maior para o menor para evitar que '11' seja pego por '1'
        sorted_nums = sorted(footnotes.keys(), key=int, reverse=True)
        
        for num in sorted_nums:
            # Pattern rigoroso: exige colagem imediata
            pattern = re.compile(rf'([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'])({num})(?![:\d])\b')
            text = pattern.sub(rf'\1[^{num}]', text)
            
        return text

    def process(self, main_text, raw_notes_blocks):
        """Orquestra a extração reversa e injeção."""
        # 1. Extrai notas baseando-se nas âncoras do texto principal
        footnotes = self.extract_and_split(main_text, raw_notes_blocks)
        
        # 2. Injeta as referências no texto principal
        refined_text = self.inject_references(main_text, footnotes)
        
        return refined_text, footnotes
