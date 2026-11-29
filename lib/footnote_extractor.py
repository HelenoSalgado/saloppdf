import re
from typing import Dict, List, Tuple
from core.globals.regex_catalog import RegexCatalog

class FootnoteExtractor:
    """
    Extrator e injetor de notas de rodapé de alta fidelidade e precisão estática.
    Segue os princípios de Clean Architecture e SOLID:
    - Extrai notas sequenciais de blocos descartados pelo OCR (MinerU).
    - Protege integralmente citações bíblicas, anos, cabeçalhos e sumários.
    - Injeta âncoras de forma contextual e sequencial no corpo do texto.
    """

    def is_garbage(self, text: str) -> bool:
        """
        Identifica de forma puramente algorítmica e estrutural se o bloco descartado é ruído
        (números de página isolados, cabeçalhos de corrida/running headers, marcadores de layout).
        """
        stripped = text.strip()
        if not stripped:
            return True
        # Se começar com formato de nota substantiva (ex: [1], (1), 1., 1 Texto), NÃO é ruído
        if re.match(r'^\s*(?:\[|\()?\d{1,3}(?:\]|\)|\.)?\s+[^\s\d]', stripped):
            return False
        # Linha composta apenas por números (número de página) ou marcador de layout LaTeX
        if re.match(r'^\d+\s*$', stripped) or re.match(r'^\$\s*\\textcircled\{\d+\}\s*\$$', stripped):
            return True
        # Cabeçalhos estruturais conhecidos
        if RegexCatalog.GARBAGE_DISCARDED_HEADERS.match(stripped):
            return True
        return False

    def extract_and_split(self, main_text: str, raw_blocks: List[str]) -> Dict[str, str]:
        """
        Extrai e organiza as notas de rodapé dos blocos descartados pelo MinerU de forma genérica,
        capturando continuidades de parágrafo entre páginas e desmembrando notas agrupadas.
        """
        footnotes: Dict[str, str] = {}
        last_num = None
        split_pat = RegexCatalog.get_footnote_split_pattern()

        for block in raw_blocks:
            text = block.strip()
            if not text:
                continue

            # Se for running header ou número de página, ignora sem quebrar a continuidade da nota corrente
            if self.is_garbage(text):
                continue

            matches = list(split_pat.finditer(text))
            if matches:
                # 1. Se houver texto anterior à primeira nota deste bloco, pertence à nota anterior continuada
                if matches[0].start() > 0 and last_num and last_num in footnotes:
                    prefix = text[:matches[0].start()].strip()
                    if prefix:
                        footnotes[last_num] += " " + prefix

                valid_matches = []
                for m in matches:
                    num = int(m.group(1))
                    if not footnotes:
                        if num <= 5:
                            valid_matches.append(m)
                    else:
                        curr_max = max(int(k) for k in footnotes.keys())
                        if str(num) in footnotes and num < curr_max - 2:
                            continue
                        if num <= curr_max + 10 and (num >= curr_max or num >= curr_max - 2):
                            valid_matches.append(m)

                if valid_matches:
                    for i, m in enumerate(valid_matches):
                        num_str = m.group(1)
                        start_content = m.end()
                        end_content = valid_matches[i + 1].start() if i + 1 < len(valid_matches) else len(text)
                        content = text[start_content:end_content].strip()
                        footnotes[num_str] = content
                        last_num = num_str
                elif last_num and last_num in footnotes:
                    footnotes[last_num] += " " + text
            elif last_num and last_num in footnotes:
                # Bloco de continuação sem nenhuma nova nota
                footnotes[last_num] += " " + text

        # Limpeza e normalização estrutural das notas
        structural_tail = re.compile(r'\s+(?:[A-ZÀ-Úa-zà-ú]{2,}\s+[IVXLCDM\d]+)+\s*$', re.IGNORECASE)
        for k in list(footnotes.keys()):
            content = footnotes[k]
            content = structural_tail.sub('', content)
            content = re.sub(r'\s+', ' ', content).replace('↩', '').strip()
            content = re.sub(r'\s+\$\s*\\textcircled\{\d+\}\s*\$', '', content).strip()
            footnotes[k] = content

        return footnotes

    def inject_references(self, text: str, footnotes: Dict[str, str]) -> str:
        """
        Injeta as chamadas das notas no texto principal garantindo:
        1. Pré-conversão de sobrescritos explícitos (^ N ou ^N).
        2. Blindagem absoluta de referências bíblicas, anos, sumários e títulos.
        3. Injeção sequencial contextual imune a colisões numéricas.
        """
        if not footnotes:
            return text

        # Passo 1: Pré-converter âncoras explícitas de sobrescrito (^ N ou ^N)
        def explicit_caret_replacer(m: re.Match) -> str:
            num = m.group(1)
            if num in footnotes:
                return f"[^{num}]"
            return m.group(0)

        text_caret = re.sub(r'(?<!\[)\^\s*(\d+)(?![:\d])\b', explicit_caret_replacer, text)

        # Passo 2: Mascaramento de áreas protegidas
        placeholders: Dict[str, str] = {}
        token_counter = 0

        def int_to_alpha(n: int) -> str:
            chars = []
            while True:
                chars.append(chr(65 + (n % 26)))
                n //= 26
                if n == 0:
                    break
            return "".join(chars)

        def mask_match(m: re.Match) -> str:
            nonlocal token_counter
            token = f"@@BLOCKED_{int_to_alpha(token_counter)}_{int_to_alpha(token_counter + 777)}@@"
            token_counter += 1
            placeholders[token] = m.group(0)
            return token

        protected_text = RegexCatalog.BIBLE_QUOTE_BLOCK.sub(mask_match, text_caret)
        protected_text = RegexCatalog.FOUR_DIGIT_YEARS.sub(mask_match, protected_text)
        protected_text = RegexCatalog.TOC_LINE_PATTERN.sub(mask_match, protected_text)
        protected_text = RegexCatalog.SECTION_HEADER_ITEM.sub(mask_match, protected_text)

        # Passo 3: Injeção sequencial de cada nota restante
        sorted_nums = sorted([int(k) for k in footnotes.keys()])
        last_pos = 0

        for num in sorted_nums:
            num_str = str(num)
            if f"[^{num_str}]" in protected_text:
                pos = protected_text.find(f"[^{num_str}]")
                if pos >= 0:
                    last_pos = pos + len(f"[^{num_str}]")
                continue

            patterns = RegexCatalog.get_footnote_inject_patterns(num_str)
            pats_list = [
                ("caret", patterns["caret"]),
                ("colon_stuck", patterns["colon_stuck"]),
                ("stuck_punct", patterns["stuck_punct"]),
                ("letter_stuck", patterns["letter_stuck"]),
            ]

            candidates = []
            for p_name, pat in pats_list:
                m = pat.search(protected_text, last_pos)
                if m:
                    candidates.append((p_name, m))

            if not candidates:
                for p_name, pat in pats_list:
                    m = pat.search(protected_text)
                    if m:
                        candidates.append((p_name, m))

            if candidates:
                candidates.sort(key=lambda x: x[1].start())
                p_name, m = candidates[0]
                start_m, end_m = m.start(), m.end()

                if p_name == "caret":
                    replacement = f"[^{num_str}]"
                elif p_name in ("colon_stuck", "stuck_punct"):
                    prec = m.group(1)
                    replacement = f"{prec.strip()}[^{num_str}]"
                    if prec.endswith(" "):
                        replacement += " "
                else:  # letter_stuck
                    prec = m.group(1)
                    replacement = f"{prec}[^{num_str}]"

                protected_text = protected_text[:start_m] + replacement + protected_text[end_m:]
                last_pos = start_m + len(replacement)

        # Passo 4: Desmascaramento de todos os blocos protegidos
        for token, orig in placeholders.items():
            protected_text = protected_text.replace(token, orig)

        return protected_text

    def process(self, main_text: str, raw_notes_blocks: List[str]) -> Tuple[str, Dict[str, str]]:
        """Orquestra a extração e injeção completa de notas de rodapé."""
        footnotes = self.extract_and_split(main_text, raw_notes_blocks)
        refined_text = self.inject_references(main_text, footnotes)
        return refined_text, footnotes
