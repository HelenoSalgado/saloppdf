import os
import markdown
from pathlib import Path
from ebooklib import epub
from bs4 import BeautifulSoup

class EpubGenerator:
    def __init__(self, output_dir, style_css):
        PROJ_ROOT = Path(__file__).parent.parent.absolute()
        self.output_dir = Path(output_dir).absolute()
        self.ebooks_dir = self.output_dir / "ebooks"
        self.md_dir = self.output_dir / "markdown"
        style_path = Path(style_css)
        if not style_path.exists() and (PROJ_ROOT / style_path).exists():
            self.style_css = PROJ_ROOT / style_path
        else:
            self.style_css = style_path.absolute()
        self.ebooks_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, book_name, md_text, img_hashes, img_map, metadata=None):
        epub_path = self.ebooks_dir / f"{book_name}.epub"
        print(f"[*] [EPUB] Gerando: {epub_path.name}")

        book = epub.EpubBook()
        
        # Configurar Metadados Reais
        if metadata:
            book.set_title(metadata.get('title', book_name))
            book.add_author(metadata.get('author', 'Desconhecido'))
            if metadata.get('subject'):
                book.add_metadata('DC', 'description', metadata['subject'])
        else:
            book.set_title(book_name)
            book.add_author('Desconhecido')

        book.set_language('pt-BR')
        book.set_identifier(f"salop-pdf-{hash(book_name)}")

        # 1. Carregar CSS
        css_content = self.style_css.read_text(encoding='utf-8') if self.style_css.exists() else ""
        css_item = epub.EpubItem(uid="style", file_name="style/main.css", media_type="text/css", content=css_content)
        book.add_item(css_item)

        # 2. Adicionar Imagens (Garantindo que existam)
        book_img_subdir = f"images/{book_name}"
        for h in img_hashes:
            img_name = img_map[h]
            img_path = self.md_dir / book_img_subdir / img_name
            if img_path.exists():
                with open(img_path, 'rb') as f:
                    # UID deve ser alfanumérico simples
                    clean_uid = "".join(filter(str.isalnum, img_name))
                    book.add_item(epub.EpubItem(uid=clean_uid, file_name=f"{book_img_subdir}/{img_name}", media_type="image/jpeg", content=f.read()))

        # 3. Converter Markdown para HTML
        html_content = markdown.markdown(md_text, extensions=['footnotes', 'tables'])
        
        # 4. Forçar XHTML Semântico com BeautifulSoup (parser 'xml')
        # Usamos um template XHTML5 estrito
        template = f"""<?xml version='1.0' encoding='utf-8'?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="pt-BR">
<head>
    <title>{book_name}</title>
    <link href="style/main.css" rel="stylesheet" type="text/css" />
</head>
<body>
    <section epub:type="chapter" role="doc-chapter" class="chapter">
        {html_content}
    </section>
</body>
</html>"""
        
        # O parser 'xml' garante que todas as tags (br, img, hr) sejam fechadas />
        soup = BeautifulSoup(template, 'xml')

        # Ajustar Notas de Rodapé semânticas
        fn_section = soup.find('div', class_='footnote')
        if fn_section:
            fn_section.name = 'aside'
            fn_section['epub:type'] = 'footnotes'
            fn_section['role'] = 'doc-endnotes'

        # 5. Gerar TOC baseado nos H1
        toc_entries = []
        id_counter = 1
        for h1 in soup.find_all('h1'):
            title_text = h1.get_text(strip=True)
            h1['id'] = f"h1_{id_counter}"
            # Omissão silenciosa de diálogos no Sumário
            if not title_text.endswith(':') and 'Paz e graça' not in title_text:
                toc_entries.append(epub.Link("capitulo.xhtml" + f"#{h1['id']}", title_text, h1['id']))
            id_counter += 1

        # 6. Criar Capítulo e Finalizar Livro
        chapter = epub.EpubHtml(title=book_name, file_name="capitulo.xhtml", lang="pt-BR")
        chapter.content = soup.encode(encoding='utf-8')
        book.add_item(chapter)

        book.toc = tuple(toc_entries) if toc_entries else (epub.Link("capitulo.xhtml", book_name, "main"),)
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())
        
        # O spine define a ordem de leitura. Removendo 'nav' daqui, 
        # o livro começa direto no capítulo, mas o menu do leitor 
        # (baseado no add_item(EpubNav)) continua funcionando.
        book.spine = [chapter]

        epub.write_epub(str(epub_path), book, {})
        return True
