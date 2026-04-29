import os
import json
from pathlib import Path
from ebooklib import epub
from bs4 import BeautifulSoup

def inject_cover(epub_path, metadata_path):
    print(f"[*] Processando: {epub_path.name}")
    
    try:
        book = epub.read_epub(str(epub_path))
    except Exception as e:
        print(f"[!] Erro ao ler EPUB: {e}")
        return

    # Carrega metadados
    metadata = {}
    if metadata_path.exists():
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
    
    title = metadata.get('title', epub_path.stem)
    author = metadata.get('author', 'Desconhecido')
    publisher = metadata.get('producer', 'Salop PDF')
    creation_date = metadata.get('creation_date', 'Data desconhecida')

    # Cria o HTML da Capa
    cover_content = f"""<?xml version='1.0' encoding='utf-8'?>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="pt-BR">
<head>
    <title>Capa</title>
    <style>
        body {{ 
            margin: 0; padding: 0; text-align: center; font-family: sans-serif;
            display: flex; flex-direction: column; justify-content: center; height: 100%;
        }}
        .container {{ padding: 50px; border: 2px solid #333; margin: 20px; }}
        h1 {{ font-size: 2.5em; margin-bottom: 0.5em; color: #1a1a1a; }}
        h2 {{ font-size: 1.5em; font-weight: normal; color: #666; margin-bottom: 2em; }}
        .info {{ margin-top: 100px; font-size: 0.9em; color: #999; border-top: 1px solid #eee; padding-top: 20px; }}
        .tag {{ background: #4f46e5; color: white; padding: 5px 15px; border-radius: 20px; font-size: 0.7em; text-transform: uppercase; letter-spacing: 1px; }}
    </style>
</head>
<body>
    <div class="container">
        <span class="tag">Obra Acadêmica</span>
        <h1>{title}</h1>
        <h2>{author}</h2>
        
        <div class="info">
            <p><strong>Publicação:</strong> {publisher}</p>
            <p><strong>Gerado em:</strong> {creation_date}</p>
            <p style="font-size: 0.8em; margin-top: 30px;">Processado por Salop PDF v2.0</p>
        </div>
    </div>
</body>
</html>"""

    # Verifica se já existe uma capa (para não duplicar)
    for item in book.get_items_of_type(epub.EpubHtml):
        if item.file_name == 'nav_cover.xhtml':
            print(f" [!] Capa já existe em {epub_path.name}. Pulando.")
            return

    # Cria o item da capa
    cover_page = epub.EpubHtml(title='Capa', file_name='nav_cover.xhtml', lang='pt-BR')
    cover_page.content = cover_content.encode('utf-8')
    
    # Adiciona ao livro
    book.add_item(cover_page)
    
    # Ajusta o Spine para que a capa seja o primeiro item
    # Preservamos os itens existentes e inserimos a capa no início
    new_spine = ['nav', cover_page]
    for s in book.spine:
        if s != 'nav' and s != cover_page:
            new_spine.append(s)
    
    book.spine = new_spine

    # Salva o EPUB atualizado
    epub.write_epub(str(epub_path), book, {})
    print(f" [+] Capa injetada com sucesso em {epub_path.name}")

def main():
    base_dir = Path("output").absolute()
    ebooks_dir = base_dir / "ebooks"
    metadata_dir = base_dir / "metadata"

    if not ebooks_dir.exists():
        print(f"[ERROR] Pasta {ebooks_dir} não encontrada.")
        return

    epubs = list(ebooks_dir.glob("*.epub"))
    if not epubs:
        print("[!] Nenhum EPUB encontrado.")
        return

    print(f"[*] Iniciando injeção de capas em {len(epubs)} arquivos.")
    for epub_file in epubs:
        meta_file = metadata_dir / f"{epub_file.stem}.json"
        inject_cover(epub_file, meta_file)

    print("\n[SUCCESS] Processo de injeção de capas concluído.")

if __name__ == "__main__":
    main()
