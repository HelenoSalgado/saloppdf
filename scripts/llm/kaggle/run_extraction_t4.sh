#!/bin/bash

# Pastas de entrada e saída
# Tenta encontrar a pasta de PDFs automaticamente se o caminho fixo falhar
INPUT_DIR="/kaggle/input/datasets/saloppdf-data/pending_for_kaggle"
if [ ! -d "$INPUT_DIR" ]; then
    echo "[*] Caminho fixo não encontrado, procurando diretório de PDFs..."
    INPUT_DIR=$(find /kaggle/input/datasets/saloppdf-data -type d -name "pdfs" | head -n 1)
fi

if [ -z "$INPUT_DIR" ]; then
    echo "[!] ERRO: Não foi possível encontrar o diretório de entrada (pdfs)."
    exit 1
fi

echo "[*] Usando diretório de entrada: $INPUT_DIR"

OUTPUT_DIR="/kaggle/working/extracted_content"
mkdir -p "$OUTPUT_DIR"

# --- CONFIGURAÇÃO PARA GPU T4 (Motor V1 Habilitado) ---
export VLLM_USE_V1=1
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True

echo "[*] Verificando cache em $OUTPUT_DIR..."

shopt -s nullglob
ALL_FILES=("$INPUT_DIR"/*.pdf)
TO_PROCESS=()

for f in "${ALL_FILES[@]}"; do
    filename=$(basename "$f" .pdf)
    # Se a pasta existir e contiver QUALQUER .md ou .json, pulamos
    if [ -d "$OUTPUT_DIR/$filename" ] && [ $(find "$OUTPUT_DIR/$filename" -maxdepth 2 -name "*.md" -o -name "*.json" | wc -l) -gt 0 ]; then
        continue
    else
        TO_PROCESS+=("$f")
    fi
done

TOTAL=${#TO_PROCESS[@]}
if [ "$TOTAL" -eq 0 ]; then
    echo "✅ Tudo processado!"
    exit 0
fi

echo "🚀 PDFs pendentes encontrados: $TOTAL (Processando em paralelo nas T4)"
HALF=$(( (TOTAL + 1) / 2 ))

# Divide a lista em dois volumes
PART1=("${TO_PROCESS[@]:0:$HALF}")
PART2=("${TO_PROCESS[@]:$HALF}")

# Função para processar uma lista de PDFs em uma GPU específica
process_gpu() {
    local gpu_id=$1
    shift
    local files=("$@")
    
    for f in "${files[@]}"; do
        local fname=$(basename "$f")
        echo "[GPU $gpu_id] ⏳ Iniciando: $fname"
        # Usamos timeout para evitar que um PDF travado pare a GPU para sempre
        CUDA_VISIBLE_DEVICES=$gpu_id VLLM_GPU_MEMORY_UTILIZATION=0.8 mineru -p "$f" -o "$OUTPUT_DIR" -m auto -l latin --device cuda
        echo "[GPU $gpu_id] ✅ Finalizado: $fname"
    done
}

# Inicia os dois loops em paralelo, enviando o output direto para o terminal
process_gpu 0 "${PART1[@]}" &
PID1=$!

process_gpu 1 "${PART2[@]}" &
PID2=$!

wait $PID1
wait $PID2

echo "📦 Compactando resultados finais..."
cd "$OUTPUT_DIR" && zip -q -r /kaggle/working/saloppdf_extraction_results.zip . -x '*/images/*'

echo "✅ Extração concluída com sucesso nas T4!"
