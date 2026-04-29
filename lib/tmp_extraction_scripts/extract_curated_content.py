import sqlite3
import zlib
import re
import json
import os
from pathlib import Path

def clean_rvf_rtf(text):
    """Limpa tags de formato RVF/RTF/HTML comuns em softwares bíblicos."""
    if not text: return ""
    
    # Remove tags HTML simples
    text = re.sub(r'<[^>]+>', '', text)
    # Remove sequências de formatação RVF (ex: {\rtf...}, \f0, \b, \i)
    text = re.sub(r'\\([a-z]{1,32})(-?\d+)? ?', '', text)
    text = re.sub(r'\{|\}', '', text)
    # Normaliza espaços
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def process_twm_file(file_path):
    print(f"[*] Processando: {file_path.name}")
    conn = sqlite3.connect(file_path)
    cursor = conn.cursor()
    
    # Tenta obter o nome da obra ou autor dos metadados/config
    source_name = file_path.stem.replace('.dct', '').replace('.cmt', '').replace('.gbk', '')
    
    dataset = []
    
    try:
        # Verifica se as tabelas existem
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='topics'")
        has_topics = cursor.fetchone() is not None
        
        if has_topics:
            query = """
            SELECT t.subject, c.data 
            FROM topics t
            JOIN content c ON t.id = c.topic_id
            WHERE c.data IS NOT NULL
            """
        else:
            # Para bancos sem 'topics', tentamos ler ID ou similar de content
            query = "SELECT rowid, data FROM content WHERE data IS NOT NULL"
            
        cursor.execute(query)
        
        for subject, raw_data in cursor.fetchall():
            try:
                if not isinstance(subject, str):
                    subject = f"Ref_{subject}"
                
                # Descomprime se começar com x'78da' (zlib)
                if isinstance(raw_data, bytes) and raw_data.startswith(b'\x78\xda'):
                    decompressed = zlib.decompress(raw_data).decode('utf-8', errors='ignore')
                elif isinstance(raw_data, bytes):
                    decompressed = raw_data.decode('utf-8', errors='ignore')
                else:
                    decompressed = str(raw_data)
                
                clean_content = clean_rvf_rtf(decompressed)
                
                if len(clean_content) < 20: continue # Ignora entradas vazias ou muito curtas
                
                # Formata como par de Instrução/Resposta para o Fine-tuning
                # Se for dicionário: "O que significa X?"
                # Se for comentário: "Explique o trecho X"
                
                if ".dct" in file_path.name or "Dicionário" in file_path.name:
                    instruction = f"Definição concisa e objetiva de '{subject}' segundo '{source_name}'."
                elif ".cmt" in file_path.name or "Comentário" in file_path.name:
                    instruction = f"Explicação direta de '{source_name}' sobre '{subject}'."
                else:
                    instruction = f"Informação objetiva sobre '{subject}' segundo '{source_name}'."

                entry = {
                    "instruction": instruction,
                    "context": {
                        "source": source_name,
                        "subject": subject
                    },
                    "response": clean_content
                }
                dataset.append(entry)
                
            except Exception as e:
                # print(f"  [!] Erro no tópico {subject}: {e}")
                continue
                
    except Exception as e:
        print(f"  [!] Erro ao ler tabelas de {file_path.name}: {e}")
    finally:
        conn.close()
        
    return dataset

def main():
    data_dir = Path("data")
    output_file = Path("training/datasets/curated_knowledge_v1.jsonl")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    all_entries = []
    
    # Processa todos os arquivos .twm
    for twm_file in data_dir.glob("*.twm"):
        entries = process_twm_file(twm_file)
        all_entries.extend(entries)
    
    # Salva o dataset consolidado
    with open(output_file, 'w', encoding='utf-8') as f:
        for entry in all_entries:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            
    print(f"\n[+] Dataset curado gerado: {len(all_entries)} entradas em {output_file}")

if __name__ == "__main__":
    main()
