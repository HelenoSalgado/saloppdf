#!/bin/bash

# Pasta de saída no Kaggle
OUTPUT_DIR="/kaggle/working/extracted_content"

if [ ! -d "$OUTPUT_DIR" ]; then
    echo "[!] Diretório $OUTPUT_DIR não encontrado. Nada para limpar."
    exit 0
fi

echo "[*] Iniciando limpeza de pastas fantasmas em $OUTPUT_DIR..."

# Contador de pastas removidas
REMOVED_COUNT=0
TOTAL_CHECKED=0

# Itera sobre cada subdiretório (livro) em extracted_content
# ! -path "$OUTPUT_DIR" evita tentar apagar a pasta raiz
find "$OUTPUT_DIR" -maxdepth 1 -type d ! -path "$OUTPUT_DIR" | while read dir; do
    ((TOTAL_CHECKED++))
    
    # Verifica se a pasta contém pelo menos um arquivo .md ou .json
    # Se não encontrar nenhum, a pasta é considerada "fantasma" ou incompleta
    if [ $(find "$dir" -name "*.md" -o -name "*.json" | wc -l) -eq 0 ]; then
        echo "[-] Removendo pasta incompleta: $(basename "$dir")"
        rm -rf "$dir"
        ((REMOVED_COUNT++))
    fi
done

echo "------------------------------------------"
echo "✅ Limpeza concluída!"
echo "[*] Pastas verificadas: $TOTAL_CHECKED"
echo "[*] Pastas fantasmas removidas: $REMOVED_COUNT"
echo "------------------------------------------"
