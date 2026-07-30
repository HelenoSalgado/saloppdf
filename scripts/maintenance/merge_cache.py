import zipfile
import os
import shutil

zip_path = 'output/saloppdf_extraction_results.zip'
target_dir = 'output/.mineru_cache'
temp_extract_dir = '/tmp/saloppdf_cache_extract'
prefix = 'kaggle/working/extracted_content/'

if not os.path.exists(target_dir):
    os.makedirs(target_dir)

print(f"Abrindo {zip_path}...")
with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    # Listar todos os arquivos que começam com o prefixo
    members = [m for m in zip_ref.namelist() if m.startswith(prefix)]
    
    for member in members:
        # Remover o prefixo para obter o caminho relativo final
        relative_path = member[len(prefix):]
        if not relative_path:
            continue
            
        target_path = os.path.join(target_dir, relative_path)
        
        # Se for um diretório no zip (termina com /)
        if member.endswith('/'):
            if not os.path.exists(target_path):
                os.makedirs(target_path)
            continue
            
        # Se o arquivo já existe, pulamos (seguindo a instrução de verificar se faltam)
        if os.path.exists(target_path):
            continue
            
        # Garantir que o diretório pai existe
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        
        # Extrair o arquivo
        with zip_ref.open(member) as source, open(target_path, "wb") as target:
            shutil.copyfileobj(source, target)
            print(f"Extraído: {relative_path}")

print("Merge concluído.")
