import re

class FootnoteExtractor:
    def __init__(self):
        # Regex para achar números colados ou quase colados (palavra1 ou palavra 1)
        # Precedente: Letras (latino/grego) ou pontuação de fechamento
        # Lookahead: Não pode ser seguido de ':' ou outros dígitos (evita 22:46)
        # Regex para achar números colados ou quase colados (palavra1 ou palavra 1 ou palavra^1)
        self.stuck_num_pattern = re.compile(r'([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'0-9])\s*(?:\^|\^\s*)?(\d+)(?![:\d])\b')
        
        # Regex para detectar início de nota em blocos de texto: "1. Texto" ou "1 Texto" ou "[1] Texto"
        self.note_start_pattern = re.compile(r'^\[?(\d+)\]?[\.\s]+(.*)', re.DOTALL)

    def is_garbage(self, text):
        """Identifica blocos descartados que não são notas (branding, URLs, rodapés de página)."""
        # Se começar como nota numerada, não é lixo de cabeçalho/rodapé
        if re.match(r'^\s*\[?\d+\]?[\.\s]+', text.strip()):
            return False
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

    def _find_anchors(self, main_text):
        """Localiza âncoras potenciais de notas de rodapé no texto principal."""
        anchors = set()
        not_bible = r'(?!\s*(?:Pedro|João|Coríntios|Reis|Crônicas|Samuel|Tessalonicenses|Timóteo|Macabeus|Co|Ts|Tm|Sm|Rs|Cr|Pe|Jo)\b)'
        
        # Padrão 1: número colado (SEM ESPAÇO) após letra ou pontuação de fechamento
        p1 = re.compile(r'(?<!\[)([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'])(\d+)(?![:\d])' + not_bible, re.IGNORECASE)
        for m in p1.finditer(main_text):
            anchors.add(m.group(2))
            
        # Padrão 2: número após marcador de sobrescrito ^ (com ou sem espaços ao redor, ex: 3:20 ^ 2 ou palavra^15)
        p2 = re.compile(r'(?<!\[)\^\s*(\d+)(?![:\d])' + not_bible, re.IGNORECASE)
        for m in p2.finditer(main_text):
            anchors.add(m.group(1))
            
        # Padrão 3: casos como "177)" onde o número da nota ficou colado em dígito antes de parêntese/pontuação
        p3 = re.compile(r'(?<!\[)\b(\d{1,2})(\d)(?=[\)\.,;?!])')
        for m in p3.finditer(main_text):
            anchors.add(m.group(2))
            
        return anchors

    def _split_block_footnotes(self, text, anchors):
        """Divide um bloco de texto que possa conter mais de uma nota concatenada."""
        not_footnote_words = r'(?:(?:Pedro|João|Coríntios|Reis|Crônicas|Samuel|Tessalonicenses|Timóteo|Macabeus|Co|Ts|Tm|Sm|Rs|Cr|Pe|Jo|ACF|NVI|ARA|ARC|-|–|—|\$|%)\b)'
        pattern = re.compile(
            rf'(?:^|(?<=[.\)\]!?\n])\s*|(?<=\^)\s*|(?<=\$\^)\s*|(?<=\[)\s*)(?:\$\^\s*|\^\s*|\[\s*)?(\d+)(?:\]|\.)?\s+(?!{not_footnote_words})(?=[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑa-z"“\'~\\$\(])', 
            re.IGNORECASE
        )
        matches = []
        for m in pattern.finditer(text):
            num = m.group(1)
            if m.start() == 0 or num in anchors:
                matches.append((m.start(), m.end(), num))
        
        if not matches:
            return []
        
        results = []
        for i, (start, end, num) in enumerate(matches):
            next_start = matches[i + 1][0] if i + 1 < len(matches) else len(text)
            content = text[end:next_start].strip()
            content = re.sub(r'^[\~\^\s]+', '', content).strip()
            content = re.sub(r'[ \t]+', ' ', content.replace('~', ' ')).strip()
            results.append((num, content))
        return results

    def extract_and_split(self, main_text, raw_blocks):
        """
        Lógica de BUSCA REVERSA: 
        1. Identifica números potenciais no corpo (âncoras).
        2. Busca esses números nos blocos descartados.
        """
        anchors = self._find_anchors(main_text)
        
        extracted = {}
        last_num = None
        
        for block in raw_blocks:
            text = block.strip()
            if not text or self.is_garbage(text): 
                last_num = None
                continue
            
            notes_in_block = self._split_block_footnotes(text, anchors)
            
            if notes_in_block:
                for num, content in notes_in_block:
                    if num in anchors and num not in extracted:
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
        not_bible = r'(?!\s*(?:Pedro|João|Coríntios|Reis|Crônicas|Samuel|Tessalonicenses|Timóteo|Macabeus|Co|Ts|Tm|Sm|Rs|Cr|Pe|Jo)\b)'
        sorted_nums = sorted(footnotes.keys(), key=int, reverse=True)
        
        for num in sorted_nums:
            # 1. Colado (SEM espaço) após letra ou pontuação de fechamento (ex: palavra1 ou SEVERA1)
            pattern = re.compile(rf'(?<!\[)([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'])({num})(?![:\d]){not_bible}', re.IGNORECASE)
            text = pattern.sub(rf'\1[^{num}]', text)
            
            # 2. Com ^ (ex: 3:20 ^ 2 -> 3:20[^2] ou palavra ^ 15 -> palavra[^15])
            pattern_caret = re.compile(rf'(?<!\[)(?:\s*\^\s*|\^)({num})(?![:\d]){not_bible}', re.IGNORECASE)
            text = pattern_caret.sub(rf'[^{num}]', text)
            
            # 3. Casos colados em dígito anterior a parênteses/pontuação (ex: 177) -> 17[^7]) )
            pattern_stuck_digit = re.compile(rf'(?<!\[)\b(\d{{1,2}})({num})(?=[\)\.,;?!])')
            text = pattern_stuck_digit.sub(rf'\1[^{num}]', text)
            
        return text

    def process(self, main_text, raw_notes_blocks):
        """Orquestra a extração reversa e injeção."""
        # 1. Extrai notas baseando-se nas âncoras do texto principal
        footnotes = self.extract_and_split(main_text, raw_notes_blocks)
        
        # 2. Injeta as referências no texto principal
        refined_text = self.inject_references(main_text, footnotes)
        
        return refined_text, footnotes
