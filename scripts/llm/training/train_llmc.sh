#!/bin/bash
set -e

# Caminhos
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"
LLMC_DIR="$BASE_DIR/external/llm.c"

echo "[*] Iniciando fluxo de treinamento llm.c..."

# 1. Preparar dados
echo "[*] Preparando dados (.bin)..."
python3 "$SCRIPT_DIR/prepare_data_llmc.py"

# 2. Inicializar modelo
echo "[*] Inicializando modelo inicial (.bin)..."
python3 "$SCRIPT_DIR/init_model_llmc.py"

# 3. Compilar e rodar
echo "[*] Entrando em $LLMC_DIR e compilando..."
cd "$LLMC_DIR"

# Limpa o executável anterior para garantir nova compilação
rm -f train_gpt2

# Compila para CPU com OpenMP (OMP=1)
# Se você tiver uma GPU NVIDIA e o CUDA instalado, pode mudar para: make train_gpt2cu
make train_gpt2 OMP=1

echo "[*] Iniciando treinamento na CPU (Paralelo OpenMP)..."
OMP_NUM_THREADS=$(nproc) ./train_gpt2 -i data/salop_train.bin -j data/salop_val.bin

echo "[+] Treinamento finalizado ou interrompido."
