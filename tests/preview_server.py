#!/usr/bin/env python3
import os
import shutil
import zipfile
import signal
import webbrowser
from http.server import SimpleHTTPRequestHandler
import socketserver
from pathlib import Path
import hashlib
import time
from functools import partial

# Configurações
BASE_DIR = Path(__file__).parent.parent.absolute()
INPUT_DIR = BASE_DIR / "output" / "ebooks"
TEMP_DIR = BASE_DIR / "tests" / ".preview_temp"
PORT = 3000

def get_dir_hash(directory):
    if not directory.exists(): return "0"
    files = sorted(list(directory.glob("*.epub")))
    state = "".join([f"{f.name}{f.stat().st_mtime}" for f in files])
    return hashlib.md5(state.encode()).hexdigest()

class LiveReloadHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Garante que o servidor sempre aponte para a pasta temp sem dar chdir
        super().__init__(*args, directory=str(TEMP_DIR), **kwargs)

    def do_GET(self):
        if self.path == "/heartbeat":
            new_hash = get_dir_hash(INPUT_DIR)
            if new_hash != getattr(self.server, 'current_hash', ''):
                print(f"🔄 Mudança detectada! Atualizando estante...")
                setup_environment()
                self.server.current_hash = new_hash
            
            self.send_response(200)
            self.send_header("Content-type", "text/plain")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(new_hash.encode())
            return
        return super().do_GET()

    def log_message(self, format, *args): pass

def inject_reader_styles(html_path):
    try:
        content = Path(html_path).read_text(encoding='utf-8')
        reader_styles = """
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,300;0,400;0,700;1,400&amp;family=Inter:wght@400;700&amp;display=swap" rel="stylesheet" />
        <style>
            body { font-family: 'Merriweather', serif; line-height: 1.8; color: #1a1a1a; max-width: 800px; margin: 0 auto; padding: 60px 40px; background: #fdfdfd; }
            h1, h2, h3 { font-family: 'Inter', sans-serif; color: #2c3e50; margin-top: 2em; }
            p { margin-bottom: 1.5em; text-align: justify; }
            img { max-width: 100%; height: auto; display: block; margin: 2em auto; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
            .footnote-ref { vertical-align: super; font-size: 0.75em; text-decoration: none; color: #3498db; padding: 0 2px; }
            aside.footnote, div.footnote { border-top: 2px solid #eee; margin-top: 4em; padding-top: 2em; font-size: 0.9em; color: #555; }
            .back-btn {
                position: fixed; bottom: 30px; right: 30px; background: #2c3e50; color: white !important;
                width: 50px; height: 50px; border-radius: 50%; display: flex; align-items: center;
                justify-content: center; text-decoration: none; box-shadow: 0 4px 12px rgba(0,0,0,0.2);
                z-index: 1000; transition: transform 0.2s; font-family: sans-serif; font-size: 20px;
            }
            .back-btn:hover { transform: scale(1.1); }
        </style>
        <script>
        // <![CDATA[
            let currentHash = null;
            async function checkReload() {
                try {
                    const res = await fetch('/heartbeat');
                    if (res.ok) {
                        const hash = await res.text();
                        if (currentHash && hash !== currentHash) {
                            window.location.reload();
                        }
                        currentHash = hash;
                    }
                } catch (e) {}
                setTimeout(checkReload, 1500);
            }
            checkReload();
        // ]]>
        </script>
        """
        btn = f'<a href="../index.html" class="back-btn" title="Voltar">←</a>'
        content = content.replace('</head>', f"{reader_styles}</head>").replace('</body>', f"{btn}</body>")
        Path(html_path).write_text(content, encoding='utf-8')
    except: pass

def setup_environment():
    # Limpa apenas o conteúdo, sem deletar a pasta raiz (evita FileNotFoundError)
    if TEMP_DIR.exists():
        for item in TEMP_DIR.iterdir():
            if item.is_dir(): shutil.rmtree(item)
            else: item.unlink()
    else:
        TEMP_DIR.mkdir(parents=True)

    if not INPUT_DIR.exists(): return
    books_data = []
    
    for epub_file in sorted(INPUT_DIR.glob("*.epub")):
        folder_name = epub_file.stem.replace(' ', '_')
        extract_path = TEMP_DIR / folder_name
        extract_path.mkdir(exist_ok=True)
        try:
            with zipfile.ZipFile(epub_file, 'r') as zip_ref: zip_ref.extractall(extract_path)
        except: continue
        
        content_file = None
        for p in extract_path.rglob("*"):
            if p.name in ['capitulo.xhtml', 'index.html']: content_file = p
        
        if content_file:
            inject_reader_styles(content_file)
            rel_link = os.path.relpath(content_file, TEMP_DIR)
            books_data.append({'link': rel_link, 'title': epub_file.stem})
    
    # Gera Index Principal com script de reload
    html = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8"><title>Estante Salop PDF</title>
    <style>
        body {{ font-family: sans-serif; background: #f8fafc; padding: 40px; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 20px; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); text-decoration: none; color: #1e293b; border: 1px solid #e2e8f0; }}
        .card:hover {{ border-color: #2563eb; transform: translateY(-2px); }}
    </style>
    <script>
        let currentHash = null;
        setInterval(async () => {{
            try {{
                const res = await fetch('/heartbeat');
                const hash = await res.text();
                if (currentHash && hash !== currentHash) window.location.reload();
                currentHash = hash;
            }} catch(e) {{}}
        }}, 1500);
    </script></head><body><h1>📚 Estante Salop PDF</h1><div class="grid">"""
    for b in books_data:
        html += f'<a href="{b["link"]}" class="card"><div>{b["title"]}</div></a>'
    html += "</div></body></html>"
    (TEMP_DIR / "index.html").write_text(html, encoding='utf-8')

def run_server():
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(('', PORT), LiveReloadHandler) as httpd:
        httpd.current_hash = get_dir_hash(INPUT_DIR)
        print(f"🚀 Servidor em http://localhost:{PORT}")
        webbrowser.open(f"http://localhost:{PORT}")
        httpd.serve_forever()

if __name__ == "__main__":
    setup_environment()
    run_server()
