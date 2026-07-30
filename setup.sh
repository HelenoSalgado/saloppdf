#!/bin/bash

# Salop PDF - Script de Configuração Inicial (Setup)
# Este script prepara o ambiente virtual, dependências e modelos de IA.

VENV_PATH=".venv"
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

# 0. Verificação preliminar do PATH e variáveis de ambiente (uv)
if ! command -v uv &> /dev/null; then
    if [ -f "$HOME/.local/bin/env" ]; then
        echo -e "${YELLOW}i 'uv' detectado em \$HOME/.local/bin, mas não está carregado no PATH atual.${NC}"
        echo -e "${YELLOW}💡 Recomendação: Para carregar o 'uv' no terminal atual ou persistir em novas sessões:${NC}"
        echo -e "   ${GREEN}source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
        echo -e "   Para persistir permanentemente no seu shell:"
        echo -e "   ${GREEN}echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc && source ~/.bashrc${NC}"
        # Tenta carregar o ambiente do uv para a execução deste setup
        source "$HOME/.local/bin/env" 2>/dev/null || true
    elif [ -f "$HOME/.cargo/env" ]; then
        echo -e "${YELLOW}i 'uv'/cargo detectado em \$HOME/.cargo, carregando variáveis de ambiente...${NC}"
        source "$HOME/.cargo/env" 2>/dev/null || true
    fi
fi

# 1. Criação de diretórios necessários
echo -e "${YELLOW}[1/4] Criando estrutura de diretórios...${NC}"
if ! (mkdir -p data/pdfs data/raw data/processed && \
      mkdir -p output/ebooks output/metadata output/markdown output/knowledge_base && \
      mkdir -p tests/input tests/OUTPUT_TESTS); then
    echo -e "${RED}✗ Erro ao criar a estrutura de diretórios do projeto.${NC}"
    echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha nas permissões:${NC}"
    echo -e "   1. Verifique as permissões de escrita no diretório atual:"
    echo -e "      ${GREEN}ls -ld .${NC}"
    echo -e "   2. Corrija as permissões do diretório:"
    echo -e "      ${GREEN}chmod u+rwx .${NC}"
    echo -e "   3. Se o diretório pertencer a outro usuário, ajuste o proprietário:"
    echo -e "      ${GREEN}sudo chown -R \$(whoami) .${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Diretórios prontos.${NC}"

# 2. Configuração do Ambiente Virtual (Python 3.11 / UV)
echo -e "${YELLOW}[2/4] Configurando ambiente virtual Python (requer Python 3.11)...${NC}"

# Verifica se já existe um venv e se é compatível com Python 3.11 (>=3.11,<3.12)
if [ -d "$VENV_PATH" ]; then
    VENV_PY_VER=""
    if [ -f "$PYTHON" ]; then
        VENV_PY_VER=$("$PYTHON" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null || echo "")
    fi

    if [ -n "$VENV_PY_VER" ] && [ "$VENV_PY_VER" != "3.11" ]; then
        echo -e "${RED}⚠ Aviso: O ambiente virtual em $VENV_PATH está usando Python $VENV_PY_VER, que é INCOMPATÍVEL com o projeto (requer Python 3.11).${NC}"
        echo -e "${YELLOW}💡 Recomendação: O saloppdf exige Python 3.11 (>=3.11,<3.12). Removendo o ambiente incompatível para recriar com a versão correta via uv...${NC}"
        rm -rf "$VENV_PATH"
    else
        echo -e "${BLUE}i Ambiente virtual já existe em $VENV_PATH (Python $VENV_PY_VER).${NC}"
    fi
fi

if [ ! -d "$VENV_PATH" ]; then
    if command -v uv &> /dev/null; then
        echo -e "${BLUE}i Usando 'uv' para criar o ambiente virtual com Python 3.11...${NC}"
        uv python install 3.11 2>/dev/null || true
        if ! uv venv "$VENV_PATH" --python 3.11 --seed; then
            echo -e "${RED}✗ Erro ao criar o ambiente virtual com 'uv venv --python 3.11'.${NC}"
            echo -e "${YELLOW}💡 Recomendação de comandos para resolução com uv (Recomendado):${NC}"
            echo -e "   1. Atualize a variável de ambiente do uv em seu shell:"
            echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
            echo -e "   2. Instale explicitamente o Python 3.11 através do uv:"
            echo -e "      ${GREEN}uv python install 3.11${NC}"
            echo -e "   3. Recrie o ambiente virtual forçando o Python 3.11:"
            echo -e "      ${GREEN}rm -rf $VENV_PATH && uv venv $VENV_PATH --python 3.11 --seed${NC}"
            echo -e "   4. Sincronize as dependências com o lockfile do projeto:"
            echo -e "      ${GREEN}uv sync --python 3.11${NC}"
            exit 1
        fi
        echo -e "${GREEN}✓ Ambiente virtual criado em $VENV_PATH com Python 3.11 (via uv).${NC}"
    elif command -v python3.11 &> /dev/null; then
        if ! python3.11 -m venv "$VENV_PATH"; then
            echo -e "${RED}✗ Erro ao criar o ambiente virtual com 'python3.11 -m venv'.${NC}"
            echo -e "${YELLOW}💡 Recomendação de comandos para resolução:${NC}"
            echo -e "   1. Se você usa o 'uv', atualize a variável de ambiente PATH do terminal:"
            echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
            echo -e "   2. Crie o ambiente virtual via uv rodando:"
            echo -e "      ${GREEN}uv venv $VENV_PATH --python 3.11 --seed${NC}"
            echo -e "   3. Ou instale o pacote de venv do Python 3.11 no sistema (Debian/Ubuntu):"
            echo -e "      ${GREEN}sudo apt update && sudo apt install -y python3.11-venv python3.11-dev${NC}"
            exit 1
        fi
        echo -e "${GREEN}✓ Ambiente virtual criado em $VENV_PATH (via python3.11).${NC}"
    else
        echo -e "${RED}✗ Erro: Versão compatível do Python 3.11 ou 'uv' não encontrada no PATH.${NC}"
        echo -e "${YELLOW}💡 Recomendação de comandos para resolução (Instalação Rápida):${NC}"
        echo -e "   1. Instale o gerenciador 'uv' (que gerencia e instala o Python 3.11 automaticamente):"
        echo -e "      ${GREEN}curl -LsSf https://astral.sh/uv/install.sh | sh${NC}"
        echo -e "   2. Carregue as variáveis de ambiente do uv no seu shell:"
        echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}"
        echo -e "      ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
        echo -e "   3. Instale o Python 3.11 e crie o ambiente virtual compatível:"
        echo -e "      ${GREEN}uv python install 3.11 && uv venv $VENV_PATH --python 3.11 --seed${NC}"
        echo -e "   4. Alternativamente, instale o Python 3.11 no sistema operacional (Ubuntu/Debian):"
        echo -e "      ${GREEN}sudo apt update && sudo apt install -y python3.11 python3.11-venv python3.11-pip${NC}"
        exit 1
    fi
fi

echo -e "${YELLOW}Instalando/Atualizando dependências...${NC}"
if command -v uv &> /dev/null; then
    echo -e "${BLUE}i Utilizando 'uv sync' para sincronizar e instalar as dependências do projeto sob medida (Python 3.11)...${NC}"
    if ! UV_PROJECT_ENVIRONMENT="$VENV_PATH" uv sync --python 3.11 ; then
        echo -e "${RED}✗ Erro ao sincronizar dependências com 'uv sync'. Possível incompatibilidade de versão do Python ou de rede.${NC}"
        echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha no uv sync:${NC}"
        echo -e "   1. Certifique-se de carregar a variável de ambiente do uv em seu terminal:"
        echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
        echo -e "   2. Em caso de erro de timeout ou conexão (como connection reset da PyTorch), aumente o limite:"
        echo -e "      ${GREEN}HTTP_TIMEOUT=600 UV_PROJECT_ENVIRONMENT=\"$VENV_PATH\" uv sync --python 3.11${NC}"
        echo -e "   3. Se o erro for de versão incompatível ('Using Python 3.14.x environment'), recrie com Python 3.11:"
        echo -e "      ${GREEN}rm -rf $VENV_PATH && uv python install 3.11 && UV_PROJECT_ENVIRONMENT=\"$VENV_PATH\" uv sync --python 3.11${NC}"
        echo -e "   4. Limpe o cache do uv em caso de pacotes corrompidos ou downloads incompletos:"
        echo -e "      ${GREEN}uv cache clean${NC}"
        exit 1
    fi
else
    if [ ! -f "$PIP" ]; then
        echo -e "${RED}✗ Erro: Executável 'pip' não encontrado no ambiente virtual ($PIP).${NC}"
        echo -e "${YELLOW}💡 Recomendação de comandos para resolução:${NC}"
        echo -e "   1. Se você possui o 'uv', atualize sua variável de ambiente PATH:"
        echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
        echo -e "   2. Recrie o ambiente com Python 3.11 via uv (--seed):"
        echo -e "      ${GREEN}uv venv $VENV_PATH --python 3.11 --seed${NC}"
        echo -e "   3. Ou instale o pip via python3.11 no ambiente virtual existente:"
        echo -e "      ${GREEN}\"$PYTHON\" -m ensurepip --upgrade${NC}"
        exit 1
    fi

    if ! "$PIP" install --upgrade pip; then
        echo -e "${RED}✗ Erro ao atualizar o pip.${NC}"
        echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha:${NC}"
        echo -e "   1. Verifique se o ambiente está com Python 3.11 e tente rodar:"
        echo -e "      ${GREEN}\"$PYTHON\" -m pip install --upgrade pip${NC}"
        echo -e "   2. Recomendado: use o gerenciador 'uv' com variável de ambiente atualizada:"
        echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}  e  ${GREEN}uv sync --python 3.11${NC}"
        exit 1
    fi

    if [ -f "requirements.txt" ]; then
        if ! "$PIP" install -r requirements.txt; then
            echo -e "${RED}✗ Erro ao instalar dependências de requirements.txt.${NC}"
            echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha no requirements:${NC}"
            echo -e "   1. Atualize a variável de ambiente do uv e instale com Python 3.11:"
            echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}"
            echo -e "      ${GREEN}uv pip install --python \"$PYTHON\" -r requirements.txt${NC}"
            echo -e "   2. Em caso de incompatibilidade de versão do Python, recrie com uv:"
            echo -e "      ${GREEN}rm -rf $VENV_PATH && uv venv $VENV_PATH --python 3.11 --seed && uv sync --python 3.11${NC}"
            exit 1
        fi
    fi

    if ! "$PIP" install -e .; then
        echo -e "${RED}✗ Erro ao instalar o pacote 'saloppdf' em modo editável (-e .).${NC}"
        echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha na instalação ou versão do Python:${NC}"
        echo -e "   1. Se houver incompatibilidade do Python (projeto requer 3.11), recrie o ambiente com uv:"
        echo -e "      ${GREEN}source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
        echo -e "      ${GREEN}rm -rf $VENV_PATH && uv venv $VENV_PATH --python 3.11 --seed${NC}"
        echo -e "      ${GREEN}uv sync --python 3.11${NC}"
        echo -e "   2. Para verificar conflito de dependências via pip:"
        echo -e "      ${GREEN}\"$PIP\" check${NC}"
        exit 1
    fi
fi
echo -e "${GREEN}✓ Dependências instaladas com sucesso.${NC}"
if [ -d "$VENV_PATH/lib/python3.11/site-packages" ] && [ -f "sitecustomize.py" ]; then
    cp -f sitecustomize.py "$VENV_PATH/lib/python3.11/site-packages/sitecustomize.py" 2>/dev/null || true
fi

# 3. Verificação do Ollama e Modelos de IA
echo -e "${YELLOW}[3/4] Verificando Ollama e Modelos de IA...${NC}"
if command -v ollama &> /dev/null; then
    # Verifica se o gemma3:1b existe, se não, baixa
    if ! ollama list | grep -q "gemma3:1b"; then
        echo -e "${BLUE}i Baixando modelo base gemma3:1b...${NC}"
        if ! ollama pull gemma3:1b; then
            echo -e "${RED}✗ Erro ao baixar o modelo 'gemma3:1b' com 'ollama pull'.${NC}"
            echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha no Ollama:${NC}"
            echo -e "   1. Verifique se o serviço/servidor do Ollama está rodando em segundo plano:"
            echo -e "      ${GREEN}systemctl status ollama${NC}  ou  ${GREEN}ps aux | grep ollama${NC}"
            echo -e "   2. Se o Ollama estiver parado, inicie o servidor em outro terminal:"
            echo -e "      ${GREEN}ollama serve${NC}  ou  ${GREEN}sudo systemctl start ollama${NC}"
            echo -e "   3. Verifique sua conexão e tente baixar o modelo manualmente:"
            echo -e "      ${GREEN}ollama pull gemma3:1b${NC}"
        fi
    fi

    # Cria o modelo gemma3-agente com suporte a ferramentas
    if [ -f "Modelfile.agente" ]; then
        echo -e "${BLUE}i Configurando modelo gemma3-agente (Escriba Virtual)...${NC}"
        if ! ollama create gemma3-agente -f Modelfile.agente; then
            echo -e "${RED}✗ Erro ao criar o modelo 'gemma3-agente' com Ollama.${NC}"
            echo -e "${YELLOW}💡 Recomendação de comandos em caso de falha na criação do modelo:${NC}"
            echo -e "   1. Certifique-se de que o daemon/servidor do Ollama está rodando:"
            echo -e "      ${GREEN}ollama serve${NC}"
            echo -e "   2. Execute o comando manualmente a partir da raiz do projeto:"
            echo -e "      ${GREEN}ollama create gemma3-agente -f ./Modelfile.agente${NC}"
            echo -e "   3. Verifique os modelos disponíveis no seu servidor Ollama:"
            echo -e "      ${GREEN}ollama list${NC}"
        else
            echo -e "${GREEN}✓ Modelo gemma3-agente configurado com sucesso.${NC}"
        fi
    else
        echo -e "${RED}✗ Erro: Arquivo 'Modelfile.agente' não encontrado no diretório atual.${NC}"
        echo -e "${YELLOW}💡 Recomendação de comandos em caso de arquivo ausente:${NC}"
        echo -e "   1. Certifique-se de estar no diretório raiz de saloppdf:"
        echo -e "      ${GREEN}pwd && ls -la Modelfile.agente${NC}"
        echo -e "   2. Se o arquivo foi alterado ou apagado, restaure-o via git:"
        echo -e "      ${GREEN}git checkout Modelfile.agente${NC}"
    fi
else
    echo -e "${RED}⚠ Aviso: Ollama não detectado no PATH. Pulei a configuração dos modelos de IA.${NC}"
    echo -e "${YELLOW}💡 Recomendação de comandos em caso de Ollama não encontrado:${NC}"
    echo -e "   1. Se o Ollama estiver instalado em outro diretório, atualize a variável PATH:"
    echo -e "      ${GREEN}export PATH=\"/usr/local/bin:\$HOME/.ollama/bin:\$PATH\"${NC}"
    echo -e "   2. Para instalar o Ollama no Linux:"
    echo -e "      ${GREEN}curl -fsSL https://ollama.com/install.sh | sh${NC}"
    echo -e "   3. Após iniciar o serviço (${GREEN}ollama serve${NC}), baixe e configure os modelos manualmente:"
    echo -e "      ${GREEN}ollama pull gemma3:1b${NC}"
    echo -e "      ${GREEN}ollama create gemma3-agente -f Modelfile.agente${NC}"
fi

# Garante permissões de execução nos binários e scripts principais
chmod +x bin/saloppdf setup.sh 2>/dev/null || true

# 4. Finalização
echo -e "${BLUE}==============================================${NC}"
echo -e "${GREEN}CONCLUÍDO! O sistema Salop PDF está pronto.${NC}"
echo -e "${BLUE}==============================================${NC}"
echo -e ""
echo -e "Para iniciar o chat interativo (Escriba Virtual / RAG):"
echo -e "${BLUE}  .venv/bin/python3 chat.py${NC}"
echo -e "  Ou com uv (atualizando variável de ambiente):"
echo -e "${BLUE}  source \$HOME/.local/bin/env && uv run chat.py${NC}"
echo -e ""
echo -e "Para usar a CLI de processamento de PDFs:"
echo -e "${BLUE}  ./bin/saloppdf --help${NC}"
echo -e "  Ou com uv diretamente:"
echo -e "${BLUE}  source \$HOME/.local/bin/env && uv run main.py --help${NC}"
echo -e ""
echo -e "${YELLOW}💡 Guia Rápido: Resolução de Versão do Python e Variáveis com UV${NC}"
echo -e "1. Erro de Versão Incompatível do Python ('Using Python 3.14.x environment'):"
echo -e "   O saloppdf requer o Python 3.11. Para remover o ambiente incompatível e recriá-lo"
echo -e "   com a versão correta usando o 'uv', execute:"
echo -e "${GREEN}     rm -rf $VENV_PATH && uv venv $VENV_PATH --python 3.11 --seed && uv sync --python 3.11${NC}"
echo -e ""
echo -e "2. Atualizar a variável de ambiente do UV:"
echo -e "   Se o comando 'uv' não for encontrado, atualize o PATH no terminal atual:"
echo -e "${GREEN}     source \$HOME/.local/bin/env${NC}  ou  ${GREEN}export PATH=\"\$HOME/.local/bin:\$PATH\"${NC}"
echo -e ""
echo -e "3. Sincronizar dependências em caso de falha de pacotes:"
echo -e "${GREEN}     uv sync --python 3.11${NC}"
echo -e "${BLUE}==============================================${NC}"
