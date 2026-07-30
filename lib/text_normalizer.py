import re

class TextNormalizer:
    def __init__(self):
        # Mapeamento de falhas sistemáticas de extração do MinerU
        self.glyph_fixes = {
            "SEÑHOR": "SENHOR",
            "SEÑOR": "SENHOR",
            "conseqüentemente": "consequentemente",
            "Conseqüentemente": "Consequentemente",
            "inerrância": "inerrância",
            "nrrante": "inerrante",
            "esaiturístico": "escriturístico",
            "tmoeftceemens ee vnes ica": "testamentos",
            # Siglas bíblicas comuns com espaços indevidos
            " R m ": " Rm ", " S l ": " Sl ", " G l ": " Gl ", 
            " A t ": " At ", " J o ": " Jo ", " R m": " Rm",
            "1 C o ": "1Co ", "2 C o ": "2Co ", "1 T m ": "1Tm ",
            "2 T m ": "2Tm ", "1 P e ": "1Pe ", "2 P e ": "2Pe "
        }
        
        # Mapeamento de sobrescritos para notas Markdown
        self.superscripts = str.maketrans('¹²³⁴⁵⁶⁷⁸⁹⁰', '1234567890')

    def normalize(self, text):
        if not text:
            return ""

        # 1. Corrigir glifos e palavras específicas
        for fault, fix in self.glyph_fixes.items():
            text = text.replace(fault, fix)

        # 2. Corrigir referências bíblicas espalhadas (Ex: Rm ~ 1 5 . 4 -> Rm 15.4)
        def fix_biblical(m):
            num_prefix = (m.group(1) or "").replace(" ", "") + " " if m.group(1) else ""
            book = m.group(2).replace(" ", "")
            cap = m.group(3).replace(" ", "")
            vers = m.group(4).replace(" ", "")
            return f"{num_prefix}{book} {cap}.{vers}"

        text = re.sub(r'([1-3]\s+)?([A-Z]\s*[a-z]?)\s*~?\s*(\d+(?:\s+\d+)*)\s*\.\s*(\d+(?:\s+\d+)*)', 
                      fix_biblical, text)

        # 3. Limpeza de underscores residuais entre letras
        text = re.sub(r'([a-zA-Záàâãéèêíïóôõöúçñ])_([a-z])', r'\1\2', text)

        # 4. Converter sobrescritos para âncoras de nota [^n]
        def sub_superscript(match):
            val = match.group(0).translate(self.superscripts)
            return f"[^{val}]"
        
        text = re.sub(r'[¹²³⁴⁵⁶⁷⁸⁹⁰]+', sub_superscript, text)

        # 5. Normalização básica de espaços e pontuação colada
        text = text.replace(" .", ".").replace(" ,", ",").replace(" :", ":")
        text = re.sub(r' {2,}', ' ', text)

        return text.strip()
