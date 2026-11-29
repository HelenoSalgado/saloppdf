import re
from typing import List
from core.globals.regex_catalog import RegexCatalog

class HeadingOrganizer:
    """
    Componente de responsabilidade única (Clean Architecture / SOLID) encarregado de:
    1. Normalizar algoritmicamente artefatos de tracking/letter-spacing de OCR em títulos.
    2. Unificar de forma genérica títulos e subtítulos de divisões estruturais quebrados em linhas consecutivas.
    3. Reorganizar hierarquicamente os cabeçalhos Markdown de qualquer documento:
       - Nível 1 (# ): Título principal da obra no topo.
       - Nível 2 (## ): Divisões maiores e capítulos (estruturais, textuais e semiprincipais).
       - Nível 3 (### ): Seções numeradas de nível único (ex: 1. ..., 2. ..., Seção 1...).
       - Nível 4 (#### ): Subdivisões compostas (ex: 1.1 ..., a) ..., (1) ...).
    """

    def __init__(self) -> None:
        self.major_division_pat = RegexCatalog.MAJOR_DIVISION_HEADER
        self.numbered_section_pat = RegexCatalog.NUMBERED_SECTION_HEADER
        self.sub_section_pat = RegexCatalog.SUB_SECTION_HEADER

    # Padrão para des-hifenização de quebras silábicas artificiais de OCR em títulos (ex: IGUAL-MENTE -> IGUALMENTE, OBS-TÁCULOS -> OBSTÁCULOS)
    SYLLABIC_HYPHEN_BREAK = re.compile(
        r'\b([A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑa-z]+)-[ \t]*([A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑa-z]+)\b'
    )

    @classmethod
    def fix_spaced_letters(cls, text: str) -> str:
        """
        Algoritmo universal para detecção e correção de letter-spacing (tracking estendido de OCR).
        Reconstitui palavras onde caracteres individuais foram separados por espaços simples,
        mantendo a separação correta entre palavras distintas (delimitadas por múltiplos espaços).
        """
        # Normaliza ordinais sobrescritos do LaTeX (ex: 1 ^ a -> 1ª, 2 ^ o -> 2º)
        text = re.sub(r'\b(\d+)\s*\^\s*a\b', r'\1ª', text, flags=re.IGNORECASE)
        text = re.sub(r'\b(\d+)\s*\^\s*o\b', r'\1º', text, flags=re.IGNORECASE)
        text = re.sub(r'(\d+)\s*\^\s*([a-zA-Zªº])', r'\1\2', text)

        # Se o texto contiver múltiplos espaços delimitando palavras com tracking
        if re.search(r'\s{2,}', text):
            chunks = re.split(r'\s{2,}', text.strip())
            rebuilt_chunks = []
            for chunk in chunks:
                tokens = chunk.split()
                if len(tokens) >= 2 and all(len(t) == 1 for t in tokens):
                    rebuilt_chunks.append(''.join(tokens))
                else:
                    rebuilt_chunks.append(chunk)
            return ' '.join(rebuilt_chunks)

        # Se for uma única palavra longa com tracking em toda a string (ex: 'C A P Í T U L O')
        tokens = text.strip().split()
        if len(tokens) >= 3 and all(len(t) == 1 and t.isalnum() for t in tokens):
            return ''.join(tokens)

        return text

    @classmethod
    def dehyphenate_title(cls, text: str) -> str:
        """
        Remove hífens de separação silábica acidentais inseridos por quebras de linha de OCR em títulos.
        Preserva composições com prefixos legítimos (ex: inter-, anti-, pré-, pós-, super-, livre-arbítrio).
        """
        legitimate_prefixes = {
            'inter', 'anti', 'pre', 'pré', 'pos', 'pós', 'pro', 'pró', 'sub', 'super',
            'vice', 'ex', 'co', 'auto', 'semi', 'neo', 'livre', 'contra', 'sobre'
        }

        def replace_hyphen(m: re.Match) -> str:
            w1, w2 = m.group(1), m.group(2)
            if w1.lower() in legitimate_prefixes:
                return f"{w1}-{w2}"
            # Se for separação silábica evidente no meio da palavra (ex: IGUAL-MENTE, OBS-TÁCULOS, UNICI-DADE)
            return f"{w1}{w2}"

        return cls.SYLLABIC_HYPHEN_BREAK.sub(replace_hyphen, text)

    def process(self, text: str) -> str:
        """
        Percorre todo o texto Markdown e reorganiza a hierarquia de títulos de forma dinâmica.
        """
        if not text:
            return ""

        paragraphs = text.split('\n\n')
        normalized_paragraphs: List[str] = []
        i = 0
        n = len(paragraphs)
        first_title_processed = False

        while i < n:
            curr = paragraphs[i].strip()
            if not curr:
                i += 1
                continue

            if curr.startswith('#'):
                # 1. Normalização algorítmica de tracking e des-hifenização de títulos
                curr_fixed = self.fix_spaced_letters(curr)
                curr_fixed = self.dehyphenate_title(curr_fixed)
                raw_content = re.sub(r'^#+\s*', '', curr_fixed).strip()

                # 2. Fusão genérica de divisões estruturais quebradas em dois parágrafos sucessivos
                # Ex: '# CAPÍTULO II' seguido de '# EM QUE CONSISTE...'
                structural_match = re.match(
                    r'^\S+\s+(?:[IVXLCDM]+|\d+)\s*$',
                    raw_content,
                    re.IGNORECASE
                )
                if structural_match and i + 1 < n:
                    next_p = paragraphs[i + 1].strip()
                    if next_p.startswith('#') or (next_p.isupper() and len(next_p) < 200):
                        next_fixed = self.fix_spaced_letters(next_p)
                        next_fixed = self.dehyphenate_title(next_fixed)
                        next_content = re.sub(r'^#+\s*', '', next_fixed).strip()
                        # Não funde se o próximo parágrafo for outra divisão estrutural ou uma seção numerada
                        if not re.match(r'^(?:\S+\s+(?:[IVXLCDM]+|\d+)\b|\d+\.)', next_content, re.IGNORECASE):
                            raw_content = f"{raw_content} — {next_content}"
                            i += 1

                # 3. Classificação hierárquica universal
                # Nível 4: Subseções compostas (ex: 1.1 ..., a) ...)
                if self.sub_section_pat.match(raw_content):
                    normalized_paragraphs.append(f"#### {raw_content}")
                # Nível 3: Seções numeradas simples (ex: 1. TÍTULO, Seção 1)
                elif self.numbered_section_pat.match(raw_content):
                    normalized_paragraphs.append(f"### {raw_content}")
                # Nível 1: Primeiro título substantivo no topo do documento
                elif not first_title_processed:
                    normalized_paragraphs.append(f"# {raw_content}")
                    first_title_processed = True
                # Nível 2: Divisões maiores, capítulos e cabeçalhos estruturais
                else:
                    normalized_paragraphs.append(f"## {raw_content}")
            else:
                normalized_paragraphs.append(curr)

            i += 1

        return '\n\n'.join(normalized_paragraphs)
