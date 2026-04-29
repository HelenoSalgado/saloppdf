import json
import re
import hashlib
import shutil
from pathlib import Path
from lib.footnote_extractor import FootnoteExtractor
from lib.latex_converter import LatexConverter
from lib.text_normalizer import TextNormalizer

class MarkdownRefinerTestable:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir).absolute()
        self.md_dir = self.output_dir / "markdown_test"
        self.json_dir = self.output_dir / "json_test"
        self.fn_extractor = FootnoteExtractor()
        self.latex_converter = LatexConverter()
        self.normalizer = TextNormalizer()
        for d in [self.md_dir, self.json_dir]: d.mkdir(parents=True, exist_ok=True)

    def _get_hash(self, file_path):
        hasher = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def clean_latex_artifacts(self, text):
        return self.latex_converter.convert(text)

    def join_broken_paragraphs(self, text):
        """Limpeza final de quebras de linha residuais preservando a estrutura."""
        # 1. De-hyphenation (hífens no fim da linha)
        text = re.sub(r'([a-zA-Záàâãéèêíïóôõöúçñ])-\n\s*([a-zA-Záàâãéèêíïóôõöúçñ])', r'\1\2', text)
        
        # 2. Normalizar espaços e quebras múltiplas
        text = re.sub(r' {2,}', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def refine(self, book_name, mineru_auto_dir):
        md_files = list(mineru_auto_dir.glob("*.md"))
        if not md_files: return "", set(), {}
        
        md_file = md_files[0]
        json_file = mineru_auto_dir / f"{md_file.stem}_content_list.json"
        middle_json = mineru_auto_dir / f"{md_file.stem}_middle.json"
        
        md_blocks = []
        pending_pages = [] 
        terminal_punctuations = ('.', '!', '?', ':', '"', '”', '’')

        if middle_json.exists():
            with open(middle_json, 'r', encoding='utf-8') as f:
                data = json.load(f)
                pdf_info = data.get("pdf_info", [])
                
                for p_idx, page in enumerate(pdf_info):
                    page_num = p_idx + 1
                    pending_pages.append(page_num)
                    
                    for block in page.get("para_blocks", []):
                        lines = []
                        for line in block.get("lines", []):
                            line_text = " ".join([span.get("content", "") for span in line.get("spans", [])])
                            lines.append(line_text)
                        
                        raw_text = " ".join(lines).strip()
                        block_text = self.normalizer.normalize(raw_text)
                        if not block_text: continue
                        
                        btype = block.get("type", "text")

                        # LOGICA DE PAGINAÇÃO SEMÂNTICA (FILA)
                        if pending_pages:
                            last_block = md_blocks[-1] if md_blocks else ""
                            # Se o pensamento anterior fechou ou o bloco atual é título/tabela, descarrega a fila
                            if not last_block or last_block.endswith(terminal_punctuations) or btype in ("title", "table"):
                                # Omitir páginas intermediárias sem conteúdo: pega apenas a última da fila
                                p_num = pending_pages[-1]
                                md_blocks.append(f"\n--- *p. {p_num}* ---\n")
                                pending_pages = []

                        if btype == "title":
                            md_blocks.append(f"# {block_text}")
                        elif btype == "table":
                            md_blocks.append(f"\n{block_text}\n")
                        else:
                            # CRITÉRIO DE UNIÃO: 
                            # 1. Bloco anterior não termina em pontuação terminal
                            # 2. Bloco anterior não é Título ou Marcador
                            # 3. Bloco anterior é longo o suficiente (evita unir autores/assinaturas)
                            if (md_blocks and 
                                not md_blocks[-1].endswith(terminal_punctuations) and 
                                not md_blocks[-1].startswith(('#', '---', '\n')) and
                                len(md_blocks[-1]) > 60):
                                
                                md_blocks[-1] = md_blocks[-1] + " " + block_text
                            else:
                                md_blocks.append(block_text)
                        
                        # Tenta descarregar a fila se o pensamento fechou neste bloco
                        if pending_pages and md_blocks[-1].endswith(terminal_punctuations):
                            p_num = pending_pages[-1]
                            md_blocks.append(f"\n--- *p. {p_num}* ---\n")
                            pending_pages = []
            
            # Limpeza final
            if pending_pages:
                p_num = pending_pages[-1]
                md_blocks.append(f"\n--- *p. {p_num}* ---\n")
                pending_pages = []
        else:
            md_text = self.normalizer.normalize(md_file.read_text(encoding='utf-8'))
            md_blocks = [md_text]

        md_text = "\n\n".join(md_blocks)
        md_text = self.clean_latex_artifacts(md_text)
        md_text = self.join_broken_paragraphs(md_text)

        # Notas de Rodapé (Simplificado para o teste)
        raw_notes_blocks = []
        if json_file.exists():
            with open(json_file, 'r', encoding='utf-8') as f:
                for item in json.load(f):
                    if item.get("type") == "discarded":
                        raw_notes_blocks.append(self.normalizer.normalize(item.get("text", "")))

        md_text, footnotes = self.fn_extractor.process(md_text, raw_notes_blocks)
        
        if footnotes:
            md_text = md_text.strip() + "\n\n---\n\n### Notas de Rodapé\n\n"
            for num in sorted(footnotes.keys(), key=int):
                if f"[^{num}]" in md_text:
                    md_text += f"[^{num}]: {footnotes[num]}\n\n"

        return md_text
