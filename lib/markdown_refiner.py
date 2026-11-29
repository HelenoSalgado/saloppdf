import json
import re
import hashlib
import shutil
from pathlib import Path
from lib.footnote_extractor import FootnoteExtractor
from lib.latex_converter import LatexConverter
from lib.text_normalizer import TextNormalizer
from lib.quote_converter import QuoteConverter
from lib.heading_organizer import HeadingOrganizer
from lib.page_aware_refiner import PageAwareMarkdownRefiner, RefinedDocument
from core.globals.regex_catalog import RegexCatalog

class MarkdownRefiner:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir).absolute()
        self.md_dir = self.output_dir / "markdown"
        self.json_dir = self.output_dir / "json"
        self.fn_extractor = FootnoteExtractor()
        self.latex_converter = LatexConverter()
        self.normalizer = TextNormalizer()
        self.quote_converter = QuoteConverter()
        self.heading_organizer = HeadingOrganizer()
        for d in [self.md_dir, self.json_dir]: d.mkdir(parents=True, exist_ok=True)

    def _get_hash(self, file_path):
        hasher = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def clean_latex_artifacts(self, text):
        """Usa o conversor especializado para limpar o texto."""
        return self.latex_converter.convert(text)

    def clean_zombie_tables(self, text):
        """Identifica e limpa tabelas Markdown quebradas que confundem a IA."""
        lines = text.split('\n')
        cleaned_lines = []
        in_table = False
        table_buffer = []

        def process_table(buffer):
            # Se a tabela for muito "vazia" ou tiver apenas ruído de barras, simplifica
            rows = [r.strip() for r in buffer if '|' in r]
            if not rows: return buffer
            
            # Conta células com conteúdo real
            total_cells = 0
            empty_cells = 0
            for row in rows:
                cells = [c.strip() for c in row.split('|') if c.strip()]
                total_cells += len(cells)
                if len(cells) <= 1: empty_cells += 1

            # Se mais de 50% das linhas forem inúteis ou a tabela for ilegível, 
            # converte em texto corrido ou lista
            if total_cells < 3 or (len(rows) > 3 and empty_cells / len(rows) > 0.6):
                simplified = []
                for row in rows:
                    content = " ".join([c.strip() for c in row.split('|') if c.strip() and not re.match(r'^[- :]+$', c.strip())])
                    if content: simplified.append(f"• {content}")
                return simplified
            
            return buffer

        for line in lines:
            if '|' in line and not re.match(r'^[ \t]*[>#-*]', line): # Detecta possível linha de tabela
                in_table = True
                table_buffer.append(line)
            else:
                if in_table:
                    cleaned_lines.extend(process_table(table_buffer))
                    table_buffer = []
                    in_table = False
                cleaned_lines.append(line)
        
        if table_buffer:
            cleaned_lines.extend(process_table(table_buffer))

        return '\n'.join(cleaned_lines)

    def join_broken_paragraphs(self, text):
        """Junta parágrafos que foram quebrados indevidamente e garante quebras duplas."""
        
        # 1. Remover hífens de quebra de linha (de-hyphenation) - mais rigoroso
        text = RegexCatalog.DEHYPHENATION.sub(r'\1\2', text)

        # 2. Unir continuidade de frase (inclusive através de \n\n do Mineru se quebrado no meio da frase)
        text = RegexCatalog.PARAGRAPH_JOIN.sub(r'\1 \2', text)

        # 3. Unir padrões de diálogo/lista após dois-pontos
        text = RegexCatalog.COLON_DIALOG_JOIN.sub(r'\1 \2', text)
        
        # 4. NORMALIZAÇÃO DE ESPAÇO VERTICAL
        text = RegexCatalog.VERTICAL_WHITESPACE.sub('\n\n', text)
        
        # 5. GARANTIR QUEBRA DUPLA apenas onde parece ser fim de parágrafo
        text = RegexCatalog.PARAGRAPH_BREAK_PUNCT.sub(r'\1\n\n', text)
        
        # 6. LIMPEZA FINAL DE ESPAÇOS
        text = RegexCatalog.MULTI_SPACES.sub(' ', text)
        
        return text.strip()

    def refine(self, book_name, mineru_auto_dir):
        # Localiza o arquivo Markdown principal gerado pelo MinerU no diretório
        md_files = list(mineru_auto_dir.glob("*.md"))
        if not md_files:
            return "", set(), {}
        
        md_file = md_files[0]
        # O MinerU gera arquivos JSON e diretórios de imagens baseados no nome do MD
        json_file = mineru_auto_dir / f"{md_file.stem}_content_list.json"
        img_src_dir = mineru_auto_dir / "images"

        # 1. Processar Imagens
        img_map, hash_count, file_to_hash = {}, {}, {}
        # Usa o nome real do arquivo MD para a pasta de imagens (consistência com o MinerU)
        real_book_name = md_file.stem
        book_img_subdir = f"images/{real_book_name}"
        (self.md_dir / book_img_subdir).mkdir(parents=True, exist_ok=True)

        if img_src_dir.exists():
            for img_file in img_src_dir.glob("*.jpg"):
                h = self._get_hash(img_file)
                file_to_hash[img_file.name] = h
                hash_count[h] = hash_count.get(h, 0) + 1
                if h not in img_map: img_map[h] = img_file.name

        to_keep_hashes = {h for h, count in hash_count.items() if count <= 2}
        md_text = md_file.read_text(encoding='utf-8')
        
        def img_replacer(match):
            img_name = Path(match.group(1)).name
            h = file_to_hash.get(img_name)
            if h in to_keep_hashes:
                return f"![]({book_img_subdir}/{img_map[h]})"
            return ""

        md_text = RegexCatalog.MD_IMAGE_LINK.sub(img_replacer, md_text)

        # 2. Limpeza de Artefatos e Parágrafos
        md_text = self.clean_latex_artifacts(md_text)
        md_text = self.normalizer.normalize(md_text)
        md_text = self.clean_zombie_tables(md_text)
        md_text = self.join_broken_paragraphs(md_text)

        # 3. Extrair e Injetar Notas de Rodapé (Motor Especializado)
        raw_notes_blocks = []
        if json_file.exists():
            with open(json_file, 'r', encoding='utf-8') as f:
                for item in json.load(f):
                    if item.get("type") == "discarded":
                        raw_notes_blocks.append(self.clean_latex_artifacts(item.get("text", "").strip()))

        # Orquestra extração inteligente e injeção no texto
        md_text, footnotes = self.fn_extractor.process(md_text, raw_notes_blocks)

        # 4. Converter parágrafos de citação para formato Markdown em bloco (> )
        md_text = self.quote_converter.convert(md_text)

        # 5. Organizar e Estruturar Hierarquia de Cabeçalhos (#, ##, ###)
        md_text = self.heading_organizer.process(md_text)

        # 6. Formatar Markdown Final e Lista de Notas
        md_text = md_text.strip() + "\n\n"
        if footnotes:
            for num in sorted(footnotes.keys(), key=int):
                if f"[^{num}]" in md_text:
                    md_text += f"[^{num}]: {footnotes[num]}\n\n"

        # 5. Salvar
        (self.md_dir / f"{book_name}.md").write_text(md_text, encoding='utf-8')
        json_data = {"title": book_name, "content": md_text, "footnotes": footnotes}
        (self.json_dir / f"{book_name}.json").write_text(json.dumps(json_data, indent=4, ensure_ascii=False), encoding='utf-8')

        for h in to_keep_hashes:
            shutil.copy(img_src_dir / img_map[h], self.md_dir / book_img_subdir / img_map[h])

        return md_text, to_keep_hashes, img_map

    def refine_page_aware(
        self,
        book_name: str,
        mineru_auto_dir: str | Path,
        *,
        contenthash: str = "",
        write_outputs: bool = False,
    ) -> RefinedDocument:
        """Refina saída do MinerU preservando marcações de página (`<!-- page: N -->`)."""
        refiner = PageAwareMarkdownRefiner()
        doc = refiner.refine_mineru_dir(
            title=book_name,
            mineru_auto_dir=Path(mineru_auto_dir),
            contenthash=contenthash,
        )
        if write_outputs:
            stem = contenthash or book_name
            (self.md_dir / f"{stem}.md").write_text(doc.markdown, encoding="utf-8")
            (self.json_dir / f"{stem}.json").write_text(
                json.dumps(doc.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        return doc
