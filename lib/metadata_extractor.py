import subprocess
import json
import re
from pathlib import Path

class MetadataExtractor:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir).absolute()
        self.meta_dir = self.output_dir / "metadata"
        self.meta_dir.mkdir(parents=True, exist_ok=True)

    def extract(self, pdf_path):
        # Converte para Path objeto
        pdf_path = Path(pdf_path)
        # Caminho absoluto para leitura, mas relativo para o metadado
        pdf_abs_path = pdf_path.absolute()
        
        # Tenta calcular o caminho relativo à raiz do projeto (CWD)
        try:
            pdf_rel_path = pdf_abs_path.relative_to(Path.cwd())
        except ValueError:
            # Caso o arquivo esteja fora da árvore do projeto, usa o nome do arquivo
            pdf_rel_path = pdf_path

        book_name = pdf_path.stem
        json_path = self.meta_dir / f"{book_name}.json"

        print(f"[*] [META] Extraindo metadados de: {book_name}")
        
        try:
            # Executa pdfinfo do pacote poppler
            result = subprocess.run(['pdfinfo', str(pdf_abs_path)], 
                                 capture_output=True, text=True, check=True)
            
            raw_meta = result.stdout
            metadata = {
                "title": book_name, # Fallback padrão: Nome original do PDF (sem normalização)
                "author": "Desconhecido",
                "subject": "",
                "keywords": "",
                "creator": "",
                "producer": "",
                "creation_date": "",
                "pdf_path": str(pdf_rel_path)
            }

            # Faz o parse das linhas do pdfinfo
            for line in raw_meta.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip().lower()
                    value = value.strip()
                    
                    if key == "title" and value: metadata["title"] = value
                    elif key == "author": metadata["author"] = value
                    elif key == "subject": metadata["subject"] = value
                    elif key == "keywords": metadata["keywords"] = value
                    elif key == "creator": metadata["creator"] = value
                    elif key == "producer": metadata["producer"] = value
                    elif key == "creationdate": metadata["creation_date"] = value

            # Salva o JSON
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=4, ensure_ascii=False)
            
            return metadata
        except Exception as e:
            print(f"    [!] Erro ao extrair metadados: {e}")
            # Retorna metadados básicos em caso de falha
            return {"title": book_name, "author": "Desconhecido"}
