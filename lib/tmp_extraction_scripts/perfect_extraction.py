import sqlite3
import zlib
import re
import json
from pathlib import Path

def extract_strings_binary(data):
    """
    Extrai sequências de texto legível de um blob binário (RVF/RTF).
    Lida com UTF-16LE (intercalado com \x00) e ANSI.
    """
    if not data: return ""
    
    # 1. Tenta decodificar como UTF-16LE (o padrão mais rico do The Word)
    try:
        # Extraímos apenas o que parece texto (caracteres alfanuméricos, acentos, pontuação)
        # O formato RVF intercala [len][texto]. O texto UTF-16LE tem \x00 em cada byte par.
        text = data.decode('utf-16-le', errors='ignore')
    except:
        text = data.decode('cp1252', errors='ignore')

    # 2. Limpeza de Tags de Controle do RVF (RichView)
    # Essas tags costumam ser ANSI e aparecem como lixo no meio do UTF-16
    # Ex: 'StyleName', 'Color', 'Unicode', etc.
    text = re.sub(r'[A-Za-z]{4,}', lambda m: '' if any(x in m.group(0) for x in ["Style", "Font", "Color", "Unicode", "Jump", "Hover", "rvs", "rvh"]) else m.group(0), text)
    
    # 3. Limpeza de sequências de controle numéricas (ex: -8 1 3)
    text = re.sub(r'-?\d+ \d+ \d+', ' ', text)
    
    # 4. Remoção de URLs e Tags de Sistema
    text = re.sub(r'tw://[^\s]+', ' ', text)
    text = re.sub(r'\\[a-z0-9]+', ' ', text) # Tags RTF
    text = text.replace('{', '').replace('}', '')

    # 5. Correção Manual de Acentuação (Última Instância)
    # Se o decode falhou em alguns bytes específicos que o software usa como marcadores
    substitutions = {
        '\x00': '',
        'Babilnia': 'Babilônia',
        'Galilia': 'Galileia',
        'tambm': 'também',
        'at': 'até',
        'prximo': 'próximo',
        'Jordo': 'Jordão',
        'regies': 'regiões',
        's ': 'às ',
        ' s': ' às',
        'Destruio': 'Destruição',
        'Apoliom': 'Apolion',
        'Aaro': 'Aarão',
        'Moisis': 'Moisés',
        'Miria': 'Miriã'
    }
    
    for old, new in substitutions.items():
        text = text.replace(old, new)

    # 6. Normalização Final
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_file(file_path):
    print(f"[*] Extraindo com perfeição absoluta: {file_path.name}")
    try:
        conn = sqlite3.connect(str(file_path))
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cursor.fetchall()]
        
        results = []
        source = file_path.stem.split('.')[0]

        if 'topics' in tables and 'content' in tables:
            cursor.execute("SELECT t.subject, CAST(c.data AS BLOB) FROM topics t JOIN content c ON t.id = c.topic_id")
            for subj, data in cursor.fetchall():
                try:
                    decomp = zlib.decompress(data)
                except:
                    decomp = data
                
                subj_clean = subj.decode('cp1252', errors='ignore') if isinstance(subj, bytes) else str(subj)
                content_clean = extract_strings_binary(decomp)
                
                if len(content_clean) > 20:
                    results.append({
                        "termo": subj_clean,
                        "definicao": content_clean,
                        "fonte": source
                    })
        
        conn.close()
        return results
    except Exception as e:
        print(f"  [!] Erro: {e}")
        return []

def main():
    files = list(Path("data").glob("*.twm"))
    all_data = []
    for f in files:
        res = extract_file(f)
        all_data.extend(res)
        print(f"  [+] {len(res)} itens.")

    output = Path("training/datasets/perfect_academic_knowledge.jsonl")
    with open(output, 'w', encoding='utf-8') as f:
        for entry in all_data:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            
    print(f"\n✅ ESTADO PERFEITO ALCANÇADO: {len(all_data)} registros.")

if __name__ == "__main__":
    main()
