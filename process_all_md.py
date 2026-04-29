import json
import re
import os
import zipfile
from pathlib import Path

def reconstruct_markdown(middle_json_path, content_list_path=None, v2_path=None, metadata=None):
    with open(middle_json_path, 'r', encoding='utf-8') as f:
        middle_data = json.load(f)
    
    pages = middle_data.get("pdf_info", [])
    full_text = ""
    pending_markers = []
    footnotes_content = {}
    
    # 1. COLETA DE NOTAS
    def add_to_footnotes(text):
        match = re.match(r'^\[(\d+)\]\s*(.*)', text)
        if not match:
            match = re.match(r'^\((\d+)\)\s*(.*)', text)
        if match:
            num, content = match.groups()
            content = content.strip()
            if num in footnotes_content:
                if content not in footnotes_content[num]:
                    footnotes_content[num] += " " + content
            else:
                footnotes_content[num] = content
            return True
        return False

    if v2_path and os.path.exists(v2_path):
        try:
            with open(v2_path, 'r', encoding='utf-8') as f:
                v2_data = json.load(f)
                for page_list in v2_data:
                    for item in page_list:
                        if item.get("type") == "page_footnote":
                            content_list = item.get("content", {}).get("page_footnote_content", [])
                            text = " ".join([c.get("content", "") for c in content_list]).strip()
                            if text: add_to_footnotes(text)
                        elif item.get("type") in ["paragraph", "text"]:
                            c_key = f"{item.get('type')}_content"
                            content_list = item.get("content", {}).get(c_key, [])
                            text = " ".join([c.get("content", "") for c in content_list]).strip()
                            if text:
                                bbox = item.get("bbox", [0, 0, 0, 0])
                                if bbox[1] > 850: add_to_footnotes(text)
        except: pass

    for page in pages:
        for block in page.get("para_blocks", []):
            lines = block.get("lines", [])
            b_text = " ".join([span.get("content", "") for line in lines for span in line.get("spans", [])]).strip()
            if b_text: add_to_footnotes(b_text)

    # 2. RECONSTRUÇÃO
    def convert_references(text):
        def replacer(match):
            char, num = match.groups()
            if num in footnotes_content: return f"{char}[^{num}]"
            return char
        return re.sub(r'([a-zA-Záàâãéèêíïóôõöúçñ])(\d{1,2})\b', replacer, text)

    def is_continuation(current_content, previous_text):
        if not previous_text: return False
        last_text = previous_text.rstrip()
        if not last_text or len(last_text) == 0: return False
        if last_text[-1] in (',', '-', ':', ';', '(', '—', '–'): return True
        if re.search(r'[a-zA-Z0-9]$', last_text):
            if not re.search(r'[\.?!]$', last_text):
                if re.search(r'\([0-9]+$', last_text): return True
                if current_content and current_content[0].islower(): return True
        return False

    def flush_markers(text, markers):
        if not markers: return text
        result = text.rstrip()
        if result: result += "\n\n" + "\n\n".join(markers) + "\n\n"
        else: result = "\n\n".join(markers) + "\n\n"
        return result

    for i, page in enumerate(pages):
        page_num = i + 1
        pending_markers.append(f"*p. {page_num}*")
        blocks = page.get("para_blocks", [])
        for j, block in enumerate(blocks):
            b_type = block.get("type", "text")
            lines = block.get("lines", [])
            content = " ".join([span.get("content", "").strip() for line in lines for span in line.get("spans", [])]).strip()
            if not content: continue
            if content.startswith('[') and add_to_footnotes(content): continue
            
            content = convert_references(content)
            
            if b_type == "title":
                full_text = flush_markers(full_text, pending_markers)
                pending_markers = []
                full_text += f"\n\n# {content}\n\n"
            elif b_type == "list":
                if not is_continuation(content, full_text):
                    full_text = flush_markers(full_text, pending_markers)
                    pending_markers = []
                full_text += f"\n* {content}"
            else:
                if is_continuation(content, full_text):
                    last_text = full_text.rstrip()
                    full_text = (last_text[:-1] if last_text.endswith('-') else last_text) + " " + content
                else:
                    full_text = flush_markers(full_text, pending_markers)
                    pending_markers = []
                    if not full_text.endswith("\n\n") and full_text: full_text += "\n\n"
                    full_text += content

    full_text = flush_markers(full_text, pending_markers)
    if footnotes_content:
        full_text += "\n\n---\n\n"
        for num in sorted(footnotes_content.keys(), key=lambda x: int(x) if x.isdigit() else 999):
            full_text += f"[^{num}]: {footnotes_content[num]}\n\n"

    # Injetar Metadados (YAML Frontmatter)
    header = "---\n"
    if metadata:
        for key, value in metadata.items():
            # Evita o caminho local do PDF no cabeçalho se desejar, ou mantém se for útil
            if key == "pdf_path": continue
            
            # Trata valores para garantir que fiquem entre aspas se forem strings
            if isinstance(value, str):
                # Escapa aspas duplas internas
                clean_value = value.replace('"', '\\"')
                header += f"{key}: \"{clean_value}\"\n"
            else:
                header += f"{key}: {value}\n"
    header += "---\n\n"

    return header + re.sub(r'\n{3,}', '\n\n', full_text).strip()

# PROCESSAMENTO EM MASSA
cache_dir = Path('output/.mineru_cache')
meta_dir = Path('output/metadata')
output_zip = Path('output/reconstructed_markdowns.zip')
temp_dir = Path('output/reconstructed_temp')
temp_dir.mkdir(exist_ok=True)

print("Iniciando processamento em massa...")
count = 0

for book_dir in cache_dir.iterdir():
    if not book_dir.is_dir(): continue
    
    auto_dir = book_dir / "hybrid_auto"
    if not auto_dir.exists(): continue
    
    middle = list(auto_dir.glob("*_middle.json"))
    if not middle: continue
    
    book_name = book_dir.name
    cl = auto_dir / f"{middle[0].stem.replace('_middle', '')}_content_list.json"
    v2 = auto_dir / f"{middle[0].stem.replace('_middle', '')}_content_list_v2.json"
    meta_path = meta_dir / f"{book_name}.json"
    
    metadata = {}
    if meta_path.exists():
        with open(meta_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
            
    try:
        md_result = reconstruct_markdown(str(middle[0]), str(cl), str(v2), metadata)
        (temp_dir / f"{book_name}.md").write_text(md_result, encoding='utf-8')
        count += 1
        if count % 100 == 0: print(f"Processados {count} livros...")
    except Exception as e:
        print(f"Erro ao processar {book_name}: {e}")

print(f"Criando ZIP final com {count} arquivos...")
with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
    for md_file in temp_dir.glob("*.md"):
        zipf.write(md_file, arcname=md_file.name)

print(f"Concluído! ZIP salvo em: {output_zip}")
