import os
import sys
import subprocess
from pathlib import Path

class MineruWrapper:
    def __init__(self, venv_dir, cache_dir, use_gpu=False, lang="latin"):
        # Detecta o caminho correto do binário Python (suportando .venv ou venv)
        PROJ_ROOT = Path(__file__).parent.parent.absolute()
        venv_path = Path(venv_dir)
        if not venv_path.is_absolute():
            if (PROJ_ROOT / venv_path).exists():
                venv_path = PROJ_ROOT / venv_path
            else:
                venv_path = venv_path.absolute()

        if not venv_path.exists():
            for name in [".venv", "venv"]:
                if (PROJ_ROOT / name).exists():
                    venv_path = PROJ_ROOT / name
                    break

        if sys.platform == "win32":
            self.venv_python = venv_path / "Scripts" / "python.exe"
        else:
            self.venv_python = venv_path / "bin" / "python"
            
        self.cache_dir = Path(cache_dir).absolute()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.use_gpu = use_gpu
        self.lang = lang

    def run(self, pdf_path, max_threads=4):
        book_name = pdf_path.stem
        
        # Procura a pasta de cache. O MinerU pode ter normalizado o nome do diretório.
        # Tentamos o nome exato primeiro, depois buscamos no cache por uma pasta que contenha o nome.
        output_path = self.cache_dir / book_name
        
        def check_subdirs(path):
            if not path.exists():
                return False, None
            # Só considera cache válido se houver pelo menos 1 arquivo .md dentro das pastas geradas
            for sub in ["auto", "ocr", "hybrid_auto", "pipeline", ""]:
                target = path / sub if sub else path
                if target.exists() and any(target.glob("*.md")):
                    return True, target
            # Se o diretório existe mas está vazio/sem .md (cache zumbi de execução abortada/falhada), remove para rodar de verdade
            import shutil
            try:
                shutil.rmtree(path, ignore_errors=True)
            except Exception:
                pass
            return False, None

        # 1. Tenta exatamente o nome do PDF
        exists, final_path = check_subdirs(output_path)
        if exists: return True, final_path

        # 2. Se não achou, tenta a versão normalizada do nome (para compatibilidade sem colisões de prefixo)
        import unicodedata
        ascii_name = unicodedata.normalize('NFKD', book_name).encode('ASCII', 'ignore').decode('ASCII')
        normalized_name = "".join([c if c.isalnum() or c in "._-" else "_" for c in ascii_name])
        normalized_path = self.cache_dir / normalized_name
        exists, final_path = check_subdirs(normalized_path)
        if exists: return True, final_path

        print(f"[*] [IA] Extraindo ({'GPU' if self.use_gpu else 'CPU'}): {pdf_path.name}")
        env = os.environ.copy()
        
        # Limitamos threads no subprocesso de extração
        env["OMP_NUM_THREADS"] = str(max_threads)
        env["MKL_NUM_THREADS"] = str(max_threads)
        env["NUMEXPR_NUM_THREADS"] = str(max_threads)
        
        device = "cuda" if self.use_gpu else "cpu"
        
        # Garante que usamos exatamente o executável mineru do ambiente virtual (.venv/bin/mineru)
        mineru_bin = self.venv_python.parent / "mineru"
        cmd = [
            str(mineru_bin) if mineru_bin.exists() else "mineru", 
            "-p", str(pdf_path),
            "-o", str(self.cache_dir),
            "-m", "auto",
            "-b", "pipeline",
            "--device", device
        ]
        if self.lang:
            cmd.extend(["-l", str(self.lang)])
        
        # O MinerU em alguns casos ignora num_workers do JSON, reforçamos aqui
        proj_root = str(Path(__file__).parent.parent.absolute())
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{proj_root}:{existing_pp}" if existing_pp else proj_root
        
        try:
            # Executa exibindo o progresso no terminal para clareza e monitoramento
            subprocess.run(cmd, env=env, check=True)
            # Verifica qual subdiretório real foi gerado (auto, hybrid_auto ou ocr)
            exists_after, final_path_after = check_subdirs(output_path)
            if not exists_after:
                exists_after, final_path_after = check_subdirs(normalized_path)
            
            if exists_after:
                return True, final_path_after
            else:
                print(f"[!] Erro: Diretório de saída não foi encontrado após processar {pdf_path.name}")
                return False, None
        except subprocess.CalledProcessError as e:
            print(f"[!] Erro na execução do Mineru para {pdf_path.name}")
            return False, None
