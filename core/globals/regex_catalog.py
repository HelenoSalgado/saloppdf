import re

class RegexCatalog:
    """
    Catálogo Central e Fonte Única da Verdade para Expressões Regulares do Salop PDF.
    Todos os padrões estáticos são pré-compilados no momento da importação do módulo,
    proporcionando alta performance e facilidade de manutenção.
    """
    # -------------------------------------------------------------------------
    # 1. LIVROS BÍBLICOS E ABREVIAÇÕES
    # -------------------------------------------------------------------------
    BIBLE_BOOKS_PATTERN = r'(?:Pedro|João|Coríntios|Reis|Crônicas|Samuel|Tessalonicenses|Timóteo|Macabeus|Co|Ts|Tm|Sm|Rs|Cr|Pe|Jo|ACF|NVI|ARA|ARC)'

    # -------------------------------------------------------------------------
    # 2. CITAÇÕES EM BLOCO (QuoteConverter)
    # -------------------------------------------------------------------------
    QUOTE_START = re.compile(r'^[“"«]+\s*')
    QUOTE_END = re.compile(r'[”"»]+(\s*(?:[\.\)\]!?]|\[\^|\(|$))')

    # -------------------------------------------------------------------------
    # 3. NORMALIZAÇÃO DE PARÁGRAFOS E ESPAÇOS (MarkdownRefiner & TextNormalizer)
    # -------------------------------------------------------------------------
    DEHYPHENATION = re.compile(r'([a-zA-Záàâãéèêíïóôõöúçñ])-\n+\s*([a-zA-Záàâãéèêíïóôõöúçñ])')
    PARAGRAPH_JOIN = re.compile(
        r'([a-zA-Záàâãéèêíïóôõöúçñ\u0370-\u03FF,;—–-])\n+(?![#\s\t*\-]|###|\d+[\.\)]\s)\s*([a-z\u0370-\u03FF0-9])'
    )
    COLON_DIALOG_JOIN = re.compile(r'(:)\n\s*([—–-])')
    VERTICAL_WHITESPACE = re.compile(r'\n{3,}')
    PARAGRAPH_BREAK_PUNCT = re.compile(r'([\.?!])\n(?![#\n\s\t])')
    MULTI_SPACES = re.compile(r'[ \t]+')
    MD_IMAGE_LINK = re.compile(r'!\[\]\((images/.*?)\)')
    
    BIBLICAL_SCATTERED = re.compile(r'([1-3]\s+)?([A-Z]\s*[a-z]?)\s*~?\s*(\d+(?:\s+\d+)*)\s*\.\s*(\d+(?:\s+\d+)*)')
    UNDERSCORE_CLEANUP = re.compile(r'([a-zA-Záàâãéèêíïóôõöúçñ])_([a-z])')
    SUPERSCRIPT_DIGITS = re.compile(r'[¹²³⁴⁵⁶⁷⁸⁹⁰]+')

    # -------------------------------------------------------------------------
    # 4. EXTRAÇÃO E INJEÇÃO DE NOTAS DE RODAPÉ (FootnoteExtractor)
    # -------------------------------------------------------------------------
    @classmethod
    def get_footnote_split_pattern(cls):
        """Retorna a regex para identificar o número e início de uma nota descartada."""
        not_footnote_words = rf'(?:(?:{cls.BIBLE_BOOKS_PATTERN}|-|–|—|\$|%)\b)'
        return re.compile(
            rf'(?:^|(?<=[.\)\]!?\n])\s*|(?<=\^)\s*|(?<=\$\^)\s*|(?<=\[)\s*)(?:\$\^\s*|\^\s*|\[\s*)?(\d+)(?:\]|\.)?\s+(?!{not_footnote_words})(?=[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑa-z"“\'~\\$\(])',
            re.IGNORECASE,
        )

    @classmethod
    def get_footnote_inject_patterns(cls, num):
        """
        Gera um dicionário com expressões regulares pré-compiladas para injeção
        do marcador [^num] no texto principal, evitando falsos positivos com versículos bíblicos.
        """
        not_bible = rf'(?!\s*(?:{cls.BIBLE_BOOKS_PATTERN})\b)'
        return {
            "stuck_punct": re.compile(
                rf'(?<!\[)([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'])({num})(?![:\d]){not_bible}',
                re.IGNORECASE,
            ),
            "caret": re.compile(
                rf'(?<!\[)(?:\s*\^\s*|\^)({num})(?![:\d]){not_bible}',
                re.IGNORECASE,
            ),
            "stuck_digit": re.compile(rf'(?<!\[)\b(\d{{1,2}})({num})(?=[\)\.,;?!])'),
        }
