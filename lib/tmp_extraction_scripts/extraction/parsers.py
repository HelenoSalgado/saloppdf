import re
from lib.extraction.decoder import BinaryDecoder

class BinaryStreamParser:
    """
    Motor de Engenharia de Dados:
    Busca blocos de texto significativos dentro do stream binário (RVF).
    Preserva a integridade de acentos decodificando entidades antes da limpeza.
    """
    
    @staticmethod
    def extract_text(raw_bytes):
        if not raw_bytes: return ""
        
        # 1. Decodificação inicial do Stream
        if b'\x00' in raw_bytes:
            try:
                text = raw_bytes.decode('utf-16-le', errors='ignore')
            except:
                text = raw_bytes.decode('cp1252', errors='replace')
        else:
            text = raw_bytes.decode('cp1252', errors='replace')

        # 2. Decodificação de Entidades RTF (ó, ê, ã, etc)
        # CRÍTICO: Deve ocorrer antes de remover as barras invertidas
        text = BinaryDecoder.decode_entities(text)

        # 3. Limpeza de Metadados de Controle (Linhas de Configuração)
        lines = text.splitlines()
        clean_lines = []
        for line in lines:
            if re.match(r'^-?\d+ \d+ \d+', line): continue
            if any(ctrl in line for ctrl in ["Style", "Font", "Color", "Unicode", "Jump", "Hover", "rvs", "rvh"]): continue
            clean_lines.append(line)
        text = " ".join(clean_lines)

        # 4. Limpeza de Tags de Formatação Residuais (\par, \b, \i, \fsN)
        # Remove qualquer \ seguido de caracteres alfanuméricos
        text = re.sub(r'\\[a-z0-9]+', ' ', text)
        
        # 5. Remoção de Caracteres de Agrupamento e Barras Perdidas
        text = text.replace('{', '').replace('}', '').replace('\\', ' ')
        
        # 6. Limpeza de URLs de Sistema e Caracteres Não-Imprimíveis
        text = re.sub(r'tw://[^\s]+', ' ', text)
        text = "".join(c for c in text if ord(c) >= 32 or c in "\n\r\t")
        
        # 7. Normalização Final de Espaços e Pontuação
        text = re.sub(r'\s+', ' ', text).strip()
        text = re.sub(r'\s+([.,;!?)])', r'\1', text)
        
        return text

class EntryFormatter:
    @staticmethod
    def dictionary(source, term, definition):
        return {
            "instruction": f"Segundo a obra '{source}', qual a definição do termo '{term}'?",
            "context": {"source": source, "type": "dictionary"},
            "response": definition
        }

    @staticmethod
    def commentary(source, reference, content):
        return {
            "instruction": f"Forneça o comentário de '{source}' sobre a passagem ou assunto '{reference}'.",
            "context": {"source": source, "type": "commentary"},
            "response": content
        }
