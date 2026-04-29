import json
import re
from pathlib import Path

class DeepAcademicPreparer:
    def __init__(self, md_dir, metadata_dir):
        self.md_dir = Path(md_dir)
        self.metadata_dir = Path(metadata_dir)

    def parse_markdown(self, md_path):
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content.strip()

    def get_metadata(self, title):
        meta_path = self.metadata_dir / f"{title}.json"
        if meta_path.exists():
            try:
                with open(meta_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"[!] Erro ao ler metadados para {title}: {e}")
        
        return {
            "title": title, 
            "author": "Autor Desconhecido", 
            "creation_date": "S.d."
        }

    def prepare(self, output_file):
        dataset = []
        md_files = list(self.md_dir.glob("*.md"))
        print(f"[*] Processando {len(md_files)} arquivos Markdown com marcadores de página...")

        for md_file in md_files:
            title = md_file.stem
            metadata = self.get_metadata(title)
            body = self.parse_markdown(md_file)
            
            # Extração rigorosa do ano
            year_match = re.search(r'\b(20\d{2})\b', metadata.get("creation_date", ""))
            year = year_match.group(1) if year_match else "S.d."
            
            # Detecta os marcadores inteligentes injetados pelo refiner: --- *p. 1* ---
            page_splits = re.split(r'\n--- \*p\. (\d+)\* ---\n', body)
            
            if len(page_splits) == 1:
                # Se não houver marcadores, assume Sem Página (S.p.)
                page_data = [("S.p.", body)]
            else:
                # O re.split com grupo ( ) mantém o delimitador na lista resultante
                # page_splits: [texto_antes, "1", texto_p1, "2", texto_p2, ...]
                page_data = []
                # O primeiro elemento é o que vem antes do primeiro marcador (geralmente vazio ou cabeçalho)
                if page_splits[0].strip():
                    page_data.append(("S.p.", page_splits[0].strip()))
                
                for i in range(1, len(page_splits), 2):
                    page_num = page_splits[i]
                    page_content = page_splits[i+1].strip()
                    if page_content:
                        page_data.append((page_num, page_content))

            for page_num, content in page_data:
                # Divide cada página em seções por títulos para granularidade acadêmica
                sections = re.split(r'\n(?=#+ )', content)
                
                for section in sections:
                    section_text = section.strip()
                    if len(section_text) < 150: continue
                    
                    # --- Construção da Resposta (Ficha + Transcrição) ---
                    author_names = metadata['author'].split()
                    last_name = author_names[-1].upper() if author_names and metadata['author'] != "Autor Desconhecido" else "AUTOR DESCONHECIDO"
                    
                    if page_num == "S.p.":
                        citation_abnt = f"({last_name}, {year})"
                    else:
                        citation_abnt = f"({last_name}, {year}, p. {page_num})"
                        
                    pdf_rel_path = f"data/pdfs/{title}.pdf"
                    
                    response = f"# Ficha Catalográfica\n"
                    response += f"- **Obra:** {metadata['title']}\n"
                    response += f"- **Autor:** {metadata['author']}\n"
                    response += f"- **Referência:** {year} | Página: {page_num}\n"
                    response += f"- **Citação Padrão (ABNT):** {citation_abnt}\n"
                    response += f"- **Localização do Arquivo:** {pdf_rel_path}\n\n"
                    
                    response += f"# Transcrição e Conteúdo\n{section_text}\n"
                    
                    # --- Geração de Instrução ---
                    instruction = f"Atue como um arquivista teológico. Recupere a transcrição e os dados de catalogação da obra '{metadata['title']}', especificamente o conteúdo localizado na página {page_num}. Forneça a citação correta em formato ABNT."
                    
                    entry = {
                        "instruction": instruction,
                        "context": {
                            "source": metadata['title'],
                            "author": metadata['author'],
                            "page": page_num,
                            "pdf_path": pdf_rel_path
                        },
                        "response": response
                    }
                    dataset.append(entry)

        # Salva em JSONL
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            for item in dataset:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
        
        print(f"[+] Dataset acadêmico FINAL gerado: {len(dataset)} exemplos em {output_file}")

if __name__ == "__main__":
    preparer = DeepAcademicPreparer(
        "output/markdown",
        "output/metadata"
    )
    preparer.prepare("training/datasets/academic_training_final.jsonl")
