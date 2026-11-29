import re

class RegexCatalog:
    """
    Catálogo Central e Fonte Única da Verdade para Expressões Regulares do Salop PDF.
    Todos os padrões estáticos são pré-compilados no momento da importação do módulo,
    proporcionando alta performance e facilidade de manutenção.
    """
    # -------------------------------------------------------------------------
    # 1. LIVROS BÍBLICOS E ABREVIAÇÕES (CANÔNICOS E VARIANTES)
    # -------------------------------------------------------------------------
    BIBLE_BOOKS = [
        'Gênesis', 'Gn', 'Êxodo', 'Êx', 'Ex', 'Levítico', 'Lv', 'Números', 'Nm', 'Deuteronômio', 'Dt',
        'Josué', 'Js', 'Juízes', 'Jz', 'Rute', 'Rt', '1 Samuel', '1Sm', '1 Sm', '2 Samuel', '2Sm', '2 Sm',
        '1 Reis', '1Rs', '1 Rs', '2 Reis', '2Rs', '2 Rs', '1 Crônicas', '1Cr', '1 Cr', '2 Crônicas', '2Cr', '2 Cr',
        'Esdras', 'Ed', 'Neemias', 'Ne', 'Ester', 'Et', 'Jó', 'Salmos', 'Salmo', 'Sl', 'Provérbios', 'Pv',
        'Eclesiastes', 'Ec', 'Cânticos', 'Cantares', 'Ct', 'Isaías', 'Is', 'Jeremias', 'Jr', 'Lamentações', 'Lm',
        'Ezequiel', 'Ez', 'Daniel', 'Dn', 'Oseias', 'Os', 'Joel', 'Jl', 'Amós', 'Am', 'Obadias', 'Ob',
        'Jonas', 'Jn', 'Miqueias', 'Mq', 'Naum', 'Na', 'Habacuque', 'Hc', 'Sofonias', 'Sf', 'Ageu', 'Ag',
        'Zacarias', 'Zc', 'Malaquias', 'Ml', 'Mateus', 'Mt', 'Marcos', 'Mc', 'Lucas', 'Lc', 'João', 'Jo',
        'Atos', 'At', 'Romanos', 'Rm', '1 Coríntios', '1Co', '1 Co', '2 Coríntios', '2Co', '2 Co',
        'Gálatas', 'Gl', 'Efésios', 'Ef', 'Filipenses', 'Fp', 'Colossenses', 'Cl',
        '1 Tessalonicenses', '1Ts', '1 Ts', '2 Tessalonicenses', '2Ts', '2 Ts',
        '1 Timóteo', '1Tm', '1 Tm', '2 Timóteo', '2Tm', '2 Tm', 'Tito', 'Tt', 'Filemom', 'Fm',
        'Hebreus', 'Hb', 'Tiago', 'Tg', '1 Pedro', '1Pe', '1 Pe', '2 Pedro', '2Pe', '2 Pe',
        '1 João', '1Jo', '1 Jo', '2 João', '2Jo', '2 Jo', '3 João', '3Jo', '3 Jo',
        'Judas', 'Jd', 'Apocalipse', 'Ap', 'Macabeus', 'Macc'
    ]
    BIBLE_VERSIONS = ['ACF', 'NVI', 'ARA', 'ARC', 'NVT', 'NAA', 'BJ', 'NTLH', 'KJV']
    BIBLE_BOOKS_PATTERN = r'(?:' + '|'.join([re.escape(b) for b in sorted(BIBLE_BOOKS + BIBLE_VERSIONS, key=len, reverse=True)]) + r')'

    # Padrão de citação bíblica completa (entre colchetes/parênteses ou no corpo)
    BIBLE_QUOTE_BLOCK = re.compile(
        rf'\[[ \t]*(?:{BIBLE_BOOKS_PATTERN})\b[^\]]*?\]|'
        rf'\([ \t]*(?:{BIBLE_BOOKS_PATTERN})\b[^\)]*?\)|'
        rf'\b(?:{BIBLE_BOOKS_PATTERN})\s+\d+[\.:]\d+(?:[-,]\d+)*(?:;\s*\d+[\.:]\d+(?:[-,]\d+)*)*',
        re.IGNORECASE
    )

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
    FOUR_DIGIT_YEARS = re.compile(r'\b(1[4-9]\d\d|20\d\d)\b')
    TOC_LINE_PATTERN = re.compile(r'^[^\n]*?\b(?:\.{4,}|\.{2,}\s*\.{2,})\s*\d+\s*$', re.MULTILINE)
    SECTION_HEADER_ITEM = re.compile(r'^(?:#+\s*)?\d+\.\s+', re.MULTILINE)

    # -------------------------------------------------------------------------
    # 4. HIERARQUIA DE CABEÇALHOS E TÍTULOS (HeadingOrganizer)
    # -------------------------------------------------------------------------
    MAJOR_DIVISION_HEADER = re.compile(
        r'^(?:[A-ZÀ-Úa-zà-ú]{2,}\s+(?:[IVXLCDM]+|\d+|[A-Z]\b)|Pref[aá]cio|Pr[oó]logo|Ep[ií]grafe|Introdu[cç][aã]o|Sum[aá]rio|[IÍ]ndice|Conte[uú]do|Conclus[aã]o|Ep[ií]logo|Posf[aá]cio|Ap[eê]ndice|Anexo|Gloss[aá]rio|Refer[eê]ncias|Dedica[tT][oó]ria)\b',
        re.IGNORECASE
    )
    NUMBERED_SECTION_HEADER = re.compile(
        r'^(?:\d+\.\s+[A-Za-zÀ-ÖØ-öø-ÿ]|(?:Se[cç][aã]o|Artigo|T[oó]pico)\s+\d+)',
        re.IGNORECASE
    )
    SUB_SECTION_HEADER = re.compile(
        r'^(?:\d+\.\d+\.?\s+[A-Za-zÀ-ÖØ-öø-ÿ]|[a-z]\)\s+[A-Za-zÀ-ÖØ-öø-ÿ]|\(\d+\)\s+[A-Za-zÀ-ÖØ-öø-ÿ])',
        re.IGNORECASE
    )

    # -------------------------------------------------------------------------
    # 5. EXTRAÇÃO E INJEÇÃO DE NOTAS DE RODAPÉ (FootnoteExtractor)
    # -------------------------------------------------------------------------
    GARBAGE_DISCARDED_HEADERS = re.compile(
        r'^(?:[A-ZÀ-Úa-zà-ú]{2,}\s+[IVXLCDM\d]+|\d+\s*$|\$\s*\\textcircled\{\d+\}\s*\$|https?://|www\.)',
        re.IGNORECASE
    )

    @classmethod
    def get_footnote_split_pattern(cls):
        """Retorna a regex para identificar o número e início de uma nota descartada."""
        not_footnote_words = rf'(?:(?:{cls.BIBLE_BOOKS_PATTERN}|-|–|—|\$|%)\b)'
        return re.compile(
            rf'(?:^|(?<=\s)|(?<=[.\)\]!?\n])\s*|(?<=\^)\s*|(?<=\$\^)\s*)(?:\[|\()?(\d{{1,3}})(?:\]|\)|\.)?\s+(?!{not_footnote_words})(?=[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑa-z"“\'~\\$\(])',
            re.IGNORECASE
        )

    @classmethod
    def get_footnote_inject_patterns(cls, num: str):
        """
        Gera um dicionário com expressões regulares pré-compiladas para injeção
        do marcador [^num] no texto principal. A blindagem prévia já protege citações bíblicas,
        permitindo que nomes no início de frase (como 'Jó', 'Pedro', 'João') recebam notas anteriores.
        """
        return {
            "stuck_punct": re.compile(
                rf'(?<!\[)([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ\.,;?!\)"\'»”])\s*(?:(?:\^|\^\s*)?{num})(?![:\d])',
                re.IGNORECASE
            ),
            "caret": re.compile(
                rf'(?<!\[)(?:\s*\^\s*|\^)({num})(?![:\d])',
                re.IGNORECASE
            ),
            "colon_stuck": re.compile(rf'(:\s*){num}(?![:\d])'),
            "stuck_digit": re.compile(rf'(?<!\[)\b(\d{{1,2}})({num})(?=[\)\.,;?!])'),
            "letter_stuck": re.compile(rf'([a-zA-Z\u0370-\u03FFáàâãéèêíïóôõöúçñ]){num}(?![:\d])'),
        }
