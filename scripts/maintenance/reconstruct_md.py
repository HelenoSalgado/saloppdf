import json
import re
import os
from pathlib import Path

def reconstruct_markdown(middle_json_path, content_list_path=None, v2_path=None):
    with open(middle_json_path, 'r', encoding='utf-8') as f:
        middle_data = json.load(f)
    
    pages = middle_data.get("pdf_info", [])
    full_text = ""
    pending_markers = []
    footnotes_content = {}
    
    # 1. COLETA DE NOTAS (Scan exaustivo)
    def add_to_footnotes(text):
        # Captura [1] ou (1) no início do texto
        match = re.match(r'^\[(\d+)\]\s*(.*)', text)
        if not match:
            match = re.match(r'^\((\d+)\)\s*(.*)', text)
        if match:
            num, content = match.groups()
            content = content.strip()
            # Se a nota já existe, verifica se o conteúdo novo já está lá para evitar duplicação
            if num in footnotes_content:
                if content not in footnotes_content[num]:
                    footnotes_content[num] += " " + content
            else:
                footnotes_content[num] = content
            return True
        return False

    # Scan v2 (Estrutura mais rica)
    if v2_path and os.path.exists(v2_path):
        with open(v2_path, 'r', encoding='utf-8') as f:
            v2_data = json.load(f)
            for page_list in v2_data:
                for item in page_list:
                    # Se o MinerU marcou explicitamente como nota
                    if item.get("type") == "page_footnote":
                        content_list = item.get("content", {}).get("page_footnote_content", [])
                        text = " ".join([c.get("content", "") for c in content_list]).strip()
                        if text: add_to_footnotes(text)
                    # Mesmo se não marcou, se tiver o padrão [n]
                    elif item.get("type") in ["paragraph", "text"]:
                        c_key = f"{item.get('type')}_content"
                        content_list = item.get("content", {}).get(c_key, [])
                        text = " ".join([c.get("content", "") for c in content_list]).strip()
                        if text:
                            # Verifica se é rodapé pela posição (muito embaixo na página)
                            bbox = item.get("bbox", [0, 0, 0, 0])
                            if bbox[1] > 800: # Heurística para rodapé se Y > 800
                                add_to_footnotes(text)

    # Scan middle.json e content_list.json para redundância
    for page in pages:
        for block in page.get("para_blocks", []):
            lines = block.get("lines", [])
            b_text = " ".join([span.get("content", "") for line in lines for span in line.get("spans", [])]).strip()
            if b_text and add_to_footnotes(b_text): pass

    # 2. RECONSTRUÇÃO DO CORPO
    def convert_references(text):
        # Procura por letra colada em número (ex: palavra2)
        def replacer(match):
            char, num = match.groups()
            if num in footnotes_content:
                return f"{char}[^{num}]"
            return char # Se não existe nota correspondente, remove o número (OCR noise)
        
        return re.sub(r'([a-zA-Záàâãéèêíïóôõöúçñ])(\d{1,2})\b', replacer, text)

    def is_continuation(current_content, previous_text):
        if not previous_text: return False
        last_text = previous_text.rstrip()
        if not last_text: return False
        
        # Continuidade obrigatória
        if last_text[-1] in (',', '-', ':', ';', '(', '—', '–'): return True
        
        # Fim abrupto sem pontuação
        if re.search(r'[a-zA-Z0-9]$', last_text):
            if not re.search(r'[\.?!]$', last_text):
                # Se o próximo começa com minúscula ou é continuação de parêntese
                if current_content and (current_content[0].islower() or re.search(r'\([0-9]+$', last_text)):
                    return True
        return False

    def flush_markers(text, markers):
        if not markers: return text
        result = text.rstrip()
        if result:
            # Garante que o marcador não quebre o parágrafo
            result += "\n\n" + "\n\n".join(markers) + "\n\n"
        else:
            result = "\n\n".join(markers) + "\n\n"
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
            
            # Se o conteúdo for uma nota de rodapé (já coletada), pula no corpo
            if content.startswith('[') and add_to_footnotes(content):
                continue
            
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
                    # De-hyphenation
                    if last_text.endswith('-'):
                        full_text = last_text[:-1] + content
                    else:
                        full_text = last_text + " " + content
                else:
                    full_text = flush_markers(full_text, pending_markers)
                    pending_markers = []
                    if not full_text.endswith("\n\n") and full_text:
                        full_text += "\n\n"
                    full_text += content

    # 3. FINALIZAÇÃO
    full_text = flush_markers(full_text, pending_markers)
    if footnotes_content:
        full_text += "\n\n---\n\n"
        # Ordena numericamente as notas
        for num in sorted(footnotes_content.keys(), key=lambda x: int(x) if x.isdigit() else 999):
            full_text += f"[^{num}]: {footnotes_content[num]}\n\n"

    # Limpeza de excessos
    full_text = re.sub(r'\n{3,}', '\n\n', full_text)
    full_text = re.sub(r' +', ' ', full_text)
    
    return full_text.strip()

# Configuração de teste para 10 MANDAMENTOS
base_path = Path('output/.mineru_cache/10 MANDAMENTOS/hybrid_auto')
if base_path.exists():
    middle = base_path / '10 MANDAMENTOS_middle.json'
    cl = base_path / '10 MANDAMENTOS_content_list.json'
    v2 = base_path / '10 MANDAMENTOS_content_list_v2.json'
    
    print(f"Reconstruindo {base_path.parent.name}...")
    result = reconstruct_markdown(str(middle), str(cl), str(v2))
    
    output_file = Path('output/amostra_reconstruida.md')
    output_file.write_text(result, encoding='utf-8')
    print(f"Amostra salva em {output_file}")
    
    # Verificação rápida no final do arquivo
    print("\n--- Fim da amostra (Notas): ---")
    print("\n".join(result.splitlines()[-10:]))
