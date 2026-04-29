import json
import re
import os
from pathlib import Path

def denormalize_title(text):
    """Regra de desnormalização de títulos do MinerU."""
    if not text: return text
    # 1. Referências Bíblicas: "15.1_58" -> "15.1-58"
    text = re.sub(r'(\d+[:.]\d+)\s*_\s*(\d+)', r'\1-\2', text)
    # 2. Separadores: "Nome _ Sub" -> "Nome — Sub"
    text = re.sub(r'\s+_\s+', ' — ', text)
    # 3. Underlines restantes viram espaços
    text = text.replace('_', ' ')
    # 4. Limpeza de espaços duplos
    return re.sub(r' +', ' ', text).strip()

def normalize_mineru_name(name):
    """Normalização que o MinerU aplica aos nomes de arquivos."""
    return re.sub(r'[:—–—“”"\'?|*<>]', '_', name)

def is_junk(value):
    """Verifica se o valor contém lixo da Microsoft/Windows/Usuário."""
    if not value or not isinstance(value, str): return True
    lixo = ["microsoft", "word", "windows", "user", "desktop", "admin", "heleno"]
    val_lower = value.lower()
    return any(pattern in val_lower for pattern in lixo)

def fix_date(date_str):
    """Corrige '2020 -03' para '2020-03'."""
    if not date_str: return ""
    # Remove o espaço indevido antes do sinal de fuso horário (+ ou -)
    return re.sub(r'(\d{4})\s+([+-]\d{2})', r'\1\2', date_str)

def load_moodle_catalog(catalog_path):
    """Carrega o catálogo do Moodle e cria um mapa pelo nome normalizado do PDF."""
    catalog_map = {}
    if not catalog_path.exists():
        return catalog_map
    
    try:
        with open(catalog_path, 'r', encoding='utf-8') as f:
            catalog_data = json.load(f)
        
        for course in catalog_data.get("courses", []):
            course_info = {
                "course_id": course.get("id"),
                "course_name": course.get("name"),
                "category": course.get("category")
            }
            for pdf in course.get("pdfs", []):
                # Usamos o original_name (sem .pdf) para gerar a chave normalizada
                orig_name = pdf.get("original_name", "")
                if orig_name.lower().endswith(".pdf"):
                    stem = orig_name[:-4]
                else:
                    stem = orig_name
                
                key = normalize_mineru_name(stem)
                
                # Agrega info do PDF (seção) com info do curso
                catalog_map[key] = {
                    **course_info,
                    "section": pdf.get("section")
                }
    except Exception as e:
        print(f"[!] Erro ao carregar catálogo Moodle: {e}")
    
    return catalog_map

def run_fix():
    project_root = Path.cwd()
    meta_dir = project_root / "output" / "metadata"
    pdf_dir = project_root / "data" / "pdfs"
    catalog_path = project_root / "data" / "moodle_catalog.json"

    if not meta_dir.exists():
        print(f"[!] Erro: Pasta {meta_dir} não encontrada.")
        return

    moodle_map = load_moodle_catalog(catalog_path)
    print(f"[*] Catálogo Moodle carregado: {len(moodle_map)} entradas mapeadas.")

    count = 0
    for json_file in meta_dir.glob("*.json"):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 1. Título (A partir do nome do arquivo JSON)
            data["title"] = denormalize_title(json_file.stem)

            # 2. Limpeza e Substituição de Metadados
            if is_junk(data.get("producer")):
                data["producer"] = "Instituto Reformado Santo Evangelho (IRSE)"
            
            for field in ["creator", "author", "subject", "keywords"]:
                if is_junk(data.get(field)):
                    data[field] = ""

            # 3. Correção da Data
            if "creation_date" in data:
                data["creation_date"] = fix_date(data["creation_date"])
                if is_junk(data["creation_date"]):
                    data["creation_date"] = ""

            # 4. Integração com Catálogo Moodle (O seu pedido)
            # json_file.stem é o nome normalizado pelo MinerU
            extra_info = moodle_map.get(json_file.stem)
            if extra_info:
                data.update({
                    "course_id": extra_info["course_id"],
                    "course_name": extra_info["course_name"],
                    "category": extra_info["category"],
                    "section": extra_info["section"]
                })

            # 5. Caminho Relativo do PDF
            pdf_path_obj = pdf_dir / f"{json_file.stem}.pdf"
            if pdf_path_obj.exists():
                data["pdf_path"] = str(pdf_path_obj.relative_to(project_root))
            else:
                p_str = data.get("pdf_path", "")
                if p_str:
                    p_name = Path(p_str).name
                    data["pdf_path"] = f"data/pdfs/{p_name}"

            # 6. Salvar JSON corrigido e enriquecido
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            count += 1
            
        except Exception as e:
            print(f"    [!] Erro ao processar {json_file.name}: {e}")

    print(f"\n[+] SUCESSO! {count} arquivos de metadados foram processados e enriquecidos.")

if __name__ == "__main__":
    run_fix()
