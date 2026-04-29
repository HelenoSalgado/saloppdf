#!/bin/bash

# Salop PDF - Script de Configuração Inicial (Setup)
# Este script prepara o ambiente virtual, dependências e modelos de IA.

VENV_PATH="./venv"
PYTHON="$VENV_PATH/bin/python3"
PIP="$VENV_PATH/bin/pip"

# Cores para o terminal
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}==============================================${NC}"
echo -e "${BLUE}   SALOP PDF - CONFIGURAÇÃO DO SISTEMA        ${NC}"
echo -e "${BLUE}==============================================${NC}"

# 1. Criação de diretórios necessários
echo -e "${YELLOW}[1/4] Criando estrutura de diretórios...${NC}"
mkdir -p data/pdfs data/raw data/processed
mkdir -p output/ebooks output/metadata output/markdown output/knowledge_base
mkdir -p tests/input tests/OUTPUT_TESTS
echo -e "${GREEN}✓ Diretórios prontos.${NC}"

# 2. Configuração do Ambiente Virtual (Python)
echo -e "${YELLOW}[2/4] Configurando ambiente virtual Python...${NC}"
if [ ! -d "$VENV_PATH" ]; then
    python3 -m venv "$VENV_PATH"
    echo -e "${GREEN}✓ Ambiente virtual criado em $VENV_PATH${NC}"
else
    echo -e "${BLUE}i Ambiente virtual já existe.${NC}"
fi

echo -e "${YELLOW}Instalando/Atualizando dependências...${NC}"
"$PIP" install --upgrade pip
if [ -f "requirements.txt" ]; then
    "$PIP" install -r requirements.txt
fi

# Instala o pacote atual em modo editável
"$PIP" install -e .
echo -e "${GREEN}✓ Dependências instaladas.${NC}"

# 3. Verificação do Ollama e Modelo Agente
echo -e "${YELLOW}[3/4] Verificando Ollama e Modelos de IA...${NC}"
if command -v ollama &> /dev/null; then
    # Verifica se o gemma3:1b existe, se não, baixa
    if ! ollama list | grep -q "gemma3:1b"; then
        echo -e "${BLUE}i Baixando modelo base gemma3:1b...${NC}"
        ollama pull gemma3:1b
    fi

    # Cria o modelo gemma3-agente com suporte a ferramentas
    if [ -f "Modelfile.agente" ]; then
        echo -e "${BLUE}i Configurando modelo gemma3-agente (Escriba Virtual)...${NC}"
        ollama create gemma3-agente -f Modelfile.agente
        echo -e "${GREEN}✓ Modelo gemma3-agente configurado.${NC}"
    else
        echo -e "${RED}✗ Erro: Modelfile.agente não encontrado.${NC}"
    fi
else
    echo -e "${RED}⚠ Aviso: Ollama não detectado no PATH. Pulei a configuração do modelo.${NC}"
fi

# 4. Finalização
echo -e "${BLUE}==============================================${NC}"
echo -e "${GREEN}CONCLUÍDO! O sistema Salop PDF está pronto.${NC}"
echo -e ""
echo -e "Para iniciar o servidor Web:"
echo -e "${BLUE}  ./run_web.py${NC}"
echo -e ""
echo -e "Para usar a CLI:"
echo -e "${BLUE}  ./run.sh --help${NC}"
echo -e "${BLUE}==============================================${NC}"
