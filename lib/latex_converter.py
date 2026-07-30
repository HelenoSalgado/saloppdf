import re

class LatexConverter:
    def __init__(self):
        # Mapeamento de strings literais (uma barra) para Unicode
        self.symbols = {
            r'\equiv': '≡',
            r'\to': '→',
            r'\Rightarrow': '⇒',
            r'\rightarrow': '→',
            r'\longrightarrow': '⟶',
            r'\longleftarrow': '⟵',
            r'\alpha': 'α',
            r'\beta': 'β',
            r'\gamma': 'γ',
            r'\delta': 'δ',
            r'\Delta': 'Δ',
            r'\lambda': 'λ',
            r'\sigma': 'σ',
            r'\Sigma': 'Σ',
            r'\omega': 'ω',
            r'\Omega': 'Ω',
            r'\infty': '∞',
            r'\neq': '≠',
            r'\approx': '≈',
            r'\le': '≤',
            r'\leq': '≤',
            r'\ge': '≥',
            r'\geq': '≥',
            r'\times': '×',
            r'\div': '÷',
            r'\cdot': '·',
            r'\pm': '±',
            r'\in': '∈',
            r'\notin': '∉',
            r'\forall': '∀',
            r'\exists': '∃',
            r'\wedge': '∧',
            r'\vee': '∨',
            r'\neg': '¬',
            r'\subset': '⊂',
            r'\supset': '⊃',
            r'\circ': '°',
            r'\bullet': '•',
        }

    def convert(self, text):
        if not text: return ""

        # 1. Converte ordinais e decorações específicas do MinerU
        text = re.sub(r'(\d+)\s*\^\s*\{\s*\\mathsf\s*\{\s*a\s*\}\s*\}', r'\1ª', text)
        text = re.sub(r'(\d+)\s*\^\s*\{\s*\\mathsf\s*\{\s*o\s*\}\s*\}', r'\1º', text)
        text = re.sub(r'\\textcircled\{\s*(\d+)\s*\}', r'(\1)', text)

        # 2. Limpa comandos de formatação preservando o conteúdo (recursivo)
        patterns = [r'pmb', r'mathsf', r'text', r'mathbf', r'mathit', r'mathcal', r'underline', r'overline']
        for p in patterns:
            while re.search(r'\\' + p + r'\s*\{', text):
                text = re.sub(r'\\' + p + r'\s*\{\s*([^{}]*?)\s*\}', r'\1', text)

        # 3. Aplica o mapeamento de símbolos literais
        sorted_keys = sorted(self.symbols.keys(), key=len, reverse=True)
        for key in sorted_keys:
            text = text.replace(key, self.symbols[key])

        # 4. Remove delimitadores de modo matemático $ e $$
        text = re.sub(r'\${1,2}(.*?)\${1,2}', r'\1', text)

        # 5. Limpeza de barras invertidas residuais (de comandos), chaves e tildes de espaço inquebrável (~)
        text = re.sub(r'\\[a-zA-Z]+', '', text) # Remove comandos órfãos
        text = text.replace('{', '').replace('}', '').replace('\\', '').replace('~', ' ')
        
        # 6. Normalização de números quebrados por espaços e pontuação bíblica (ex: 3: 2 4 -> 3:24, 2 3 -> 23)
        text = re.sub(r'(\d)\s*:\s*(\d)', r'\1:\2', text)
        text = re.sub(r'(?<=\d)\s+(?=\d)', '', text)
        
        # 7. Normalização de espaços horizontais
        text = re.sub(r'[ \t]+', ' ', text)

        return text.strip()
