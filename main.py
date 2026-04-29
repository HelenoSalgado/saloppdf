import argparse
import os
import multiprocessing
from pathlib import Path
from functools import partial
from lib.mineru_wrapper import MineruWrapper
from lib.markdown_refiner import MarkdownRefiner
from lib.epub_generator import EpubGenerator
from lib.audio_generator import AudioGenerator
from lib.knowledge_indexer import KnowledgeIndexer
from lib.metadata_extractor import MetadataExtractor

# Variáveis globais de worker para cache de modelos
worker_tools = {}

def init_worker(args, output_path, cache_path):
    """Inicializa os modelos pesados uma única vez por processo/núcleo."""
    import torch
    
    # Se a flag --gpu estiver ativa, não limitamos threads de CPU tanto,
    # pois o peso estará na GPU.
    if not args.gpu:
        torch.set_num_threads(1)
        os.environ["OMP_NUM_THREADS"] = "1"
        os.environ["MKL_NUM_THREADS"] = "1"
    
    # Cache de instâncias
    global worker_tools
    # Passa a preferência de GPU para o MinerU wrapper
    worker_tools['mineru'] = MineruWrapper(venv_dir="./venv", cache_dir=cache_path, use_gpu=args.gpu)
    worker_tools['refiner'] = MarkdownRefiner(output_dir=output_path)
    worker_tools['meta'] = MetadataExtractor(output_dir=output_path)
    
    if args.epub:
        worker_tools['publisher'] = EpubGenerator(output_dir=output_path, style_css="style.css")
    if args.tts:
        worker_tools['audio'] = AudioGenerator(output_dir=output_path)
    if args.ai:
        worker_tools['indexer'] = KnowledgeIndexer(output_dir=output_path)

def process_book(pdf, args):
    """Processa um livro usando as ferramentas já carregadas no worker."""
    book_name = pdf.stem
    try:
        tools = worker_tools
        
        # 1. Extração
        metadata = tools['meta'].extract(pdf)
        # O MinerU wrapper agora deve lidar com a flag use_gpu interna
        success, auto_dir = tools['mineru'].run(pdf, max_threads=1)
        if not success: return False

        # 2. Refinamento
        md_text, img_hashes, img_map = tools['refiner'].refine(book_name, auto_dir)

        # 3. Geração de EPUB (Opcional)
        if 'publisher' in tools:
            tools['publisher'].generate(book_name, md_text, img_hashes, img_map, metadata=metadata)

        # 4. Áudio e Indexação (usam instâncias persistentes)
        if 'audio' in tools:
            tools['audio'].generate(book_name, md_text)
        if 'indexer' in tools:
            tools['indexer'].index(book_name)

        print(f"[+] FINALIZADO: {book_name}")
        return True
    except Exception as e:
        print(f"[ERROR] {book_name}: {e}")
        return False

def main():
    # Silencia avisos de hardware não suportado
    os.environ["TORCH_CPP_LOG_LEVEL"] = "ERROR"
    os.environ["KMP_WARNINGS"] = "0"
    
    parser = argparse.ArgumentParser(description="Salop PDF: Conversão de Alta Fidelidade")
    parser.add_argument("input", help="Pasta com PDFs")
    parser.add_argument("output", help="Pasta de saída")
    parser.add_argument("--cache", help="Pasta de cache do MinerU (Opcional)")
    parser.add_argument("--gpu", action="store_true", help="Usar GPU para extração (MinerU)")
    parser.add_argument("--cpu", action="store_true", help="Forçar uso de CPU (Padrão)")
    parser.add_argument("--epub", action="store_true", help="Gerar livros em formato EPUB")
    parser.add_argument("--tts", action="store_true", help="Gerar áudio (TTS)")
    parser.add_argument("--ai", action="store_true", help="Indexar para IA")
    parser.add_argument("--training", action="store_true", help="Treinar modelo de linguagem local")
    args = parser.parse_args()

    # Forçar CPU se solicitado
    if args.cpu:
        args.gpu = False

    # Caminhos e Instâncias
    output_path = Path(args.output).absolute()
    cache_path = Path(args.cache).absolute() if args.cache else output_path / ".mineru_cache"
    
    # Inicia os módulos
    mineru = MineruWrapper(venv_dir="./venv", cache_dir=cache_path)
    refiner = MarkdownRefiner(output_dir=output_path)
    publisher = EpubGenerator(output_dir=output_path, style_css="style.css")
    meta_extractor = MetadataExtractor(output_dir=output_path)
    
    audio_gen = None
    if args.tts:
        audio_gen = AudioGenerator(output_dir=output_path)
        
    indexer = None
    if args.ai:
        indexer = KnowledgeIndexer(output_dir=output_path)

    # Busca PDFs
    input_path = Path(args.input)
    if input_path.is_file() and input_path.suffix.lower() == ".pdf":
        pdf_files = [input_path]
    else:
        pdf_files = list(input_path.glob("*.pdf"))

    if not pdf_files:
        print("[!] Nenhum PDF encontrado.")
        return

    print(f"[*] Iniciando processamento paralelo de {len(pdf_files)} arquivos (Cores: 4).")

    # Orquestra o processamento paralelo com inicializador persistente
    with multiprocessing.Pool(
        processes=4, 
        initializer=init_worker, 
        initargs=(args, output_path, cache_path)
    ) as pool:
        worker_func = partial(process_book, args=args)
        pool.map(worker_func, pdf_files)

    # Etapa Final: Treinamento de Linguagem Local
    if args.training:
        print("\n" + "="*50)
        print("🧠 INICIANDO CICLO DE TREINAMENTO ACADÊMICO")
        print("="*50)
        
        import subprocess
        # 1. Preparar dados acadêmicos estruturados
        print("[*] Passo 1: Gerando dataset acadêmico profundo...")
        env = os.environ.copy()
        env["PYTHONPATH"] = env.get("PYTHONPATH", "") + ":."
        subprocess.run(["python", "training/prepare_academic_data.py"], env=env)
        
        # 2. Preparar dados para o formato llm.c
        print("\n[*] Passo 2: Convertendo para formato binário (llm.c)...")
        subprocess.run(["python", "prepare_llmc_data.py"])
        
        print("\n[+] Ciclo de treinamento acadêmico concluído.")

if __name__ == "__main__":
    main()
