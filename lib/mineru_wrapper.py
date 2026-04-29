import os
import sys
import subprocess
from pathlib import Path

class MineruWrapper:
    def __init__(self, venv_dir, cache_dir, use_gpu=False):
        # Detecta o caminho correto do binário Python no Windows vs Linux
        venv_path = Path(venv_dir).absolute()
        if sys.platform == "win32":
            self.venv_python = venv_path / "Scripts" / "python.exe"
        else:
            self.venv_python = venv_path / "bin" / "python"
            
        self.cache_dir = Path(cache_dir).absolute()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.use_gpu = use_gpu

    def run(self, pdf_path, max_threads=4):
        book_name = pdf_path.stem
        
        # Procura a pasta de cache. O MinerU pode ter normalizado o nome do diretório.
        # Tentamos o nome exato primeiro, depois buscamos no cache por uma pasta que contenha o nome.
        output_path = self.cache_dir / book_name
        
        def check_subdirs(path):
            for sub in ["auto", "ocr", "hybrid_auto"]:
                if (path / sub).exists():
                    return True, path / sub
            return False, None

        # 1. Tenta exatamente o nome do PDF
        exists, final_path = check_subdirs(output_path)
        if exists: return True, final_path

        # 2. Se não achou, faz uma busca no cache por uma pasta compatível
        # (Isso permite carregar o cache sem precisar de normalização manual hardcoded)
        for folder in self.cache_dir.iterdir():
            if folder.is_dir() and folder.name.startswith(book_name[:15]): # Busca aproximada para lidar com normalizações
                exists, final_path = check_subdirs(folder)
                if exists: return True, final_path

        print(f"[*] [IA] Extraindo ({'GPU' if self.use_gpu else 'CPU'}): {pdf_path.name}")
        env = os.environ.copy()
        
        # Se não usar GPU, limitamos threads para não fritar o processador em paralelo
        if not self.use_gpu:
            env["OMP_NUM_THREADS"] = str(max_threads)
            env["MKL_NUM_THREADS"] = str(max_threads)
            env["NUMEXPR_NUM_THREADS"] = str(max_threads)
        
        device = "cuda" if self.use_gpu else "cpu"
        
        cmd = [
            "mineru", 
            "-p", str(pdf_path),
            "-o", str(self.cache_dir),
            "-m", "auto",
            "--device", device
        ]
        
        # O MinerU em alguns casos ignora num_workers do JSON, reforçamos aqui
        env["PYTHONPATH"] = os.getcwd()
        
        try:
            # Aumentamos o buffer de log para não travar o processo
            subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
            return True, output_path / "auto"
        except subprocess.CalledProcessError as e:
            print(f"[!] Erro Mineru: {e.stderr}")
            return False, None
