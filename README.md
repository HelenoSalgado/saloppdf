# 📚 Salop PDF: Conversor Acadêmico & Base de Conhecimento com IA

O **Salop PDF** é uma ferramenta avançada de processamento de documentos projetada para converter PDFs acadêmicos de alta complexidade em formatos modernos e acessíveis (EPUB3, Áudio) e em bases de conhecimento vetoriais para Inteligência Artificial.

Desenvolvido originalmente para o **Instituto Reformado Santo Evangelho (IRSE)**, o projeto utiliza um pipeline modular que garante a preservação de elementos críticos como notas de rodapé, referências bíblicas e terminologia técnica em latim e grego.

---

## ✨ Principais Funcionalidades

-   **Extração de Alta Fidelidade:** Utiliza o motor `MinerU` para converter PDFs complexos em Markdown estruturado, preservando tabelas, fórmulas e formatação com suporte a idiomas/alfabetos customizáveis (`--lang`).
-   **Refinamento Acadêmico & Catálogo Universal:** Limpeza automática de artefatos de OCR, formatação de diálogos/aspas e extração inteligente de notas de rodapé (`FootnoteExtractor`) impulsionadas pelo catálogo centralizado `RegexCatalog`.
-   **Geração de EPUB3:** Criação de e-books com suporte a CSS customizado, âncoras de notas bidirecionais e metadados ricos.
-   **Multimídia (TTS):** Geração de narrações em áudio usando o motor `Kokoro`, com sotaque brasileiro e suporte a termos técnicos.
-   **Base de Conhecimento IA (RAG):** Indexação vetorial com `FAISS` para buscas semânticas profundas nos materiais processados.
-   **Persona Especializada (Escriba Virtual):** Interação por chat no terminal integrada via CLI, rodando localmente com modelos como Gemma 3:1b.
-   **Segurança & Telemetria:** Controle de tokens via `.env` protegido e telemetria de performance (TTFT) no chat RAG.

---

## 🛠️ Tecnologias Utilizadas

-   **Linguagem:** Python 3.11+
-   **Gerenciador de Pacotes/Workspace:** [UV](https://github.com/astral-sh/uv) (`.venv`)
-   **Extração:** [MinerU](https://github.com/opendatalab/MinerU) (suporte a CPU/GPU e paralelismo com `--workers`)
-   **IA/LLM:** [Ollama](https://ollama.com/) (Gemma 3:1b / Gemma 3-Agente)
-   **Busca Vetorial:** FAISS & Sentence-Transformers
-   **TTS:** Kokoro (`lib.audio_generator`)

---

## 🚀 Como Começar

### Pré-requisitos
-   Python 3.11 (Recomendado via `uv`)
-   [Ollama](https://ollama.com/) instalado e rodando (para as funcionalidades de IA)

### Instalação

1.  **Clone o repositório:**
    ```bash
    git clone https://github.com/helenosalgado/saloppdf.git
    cd saloppdf
    ```

2.  **Configure o arquivo de variáveis de ambiente (`.env`):**
    Copie o arquivo de exemplo e preencha com seus tokens (Moodle/Kaggle), caso utilize as integrações externas:
    ```bash
    cp .env.example .env
    ```

3.  **Execute o script de configuração ou sincronize com o UV:**
    ```bash
    chmod +x setup.sh
    ./setup.sh
    # Ou via UV diretamente:
    uv sync
    ```

---

## 📖 Uso

### 1. Processamento de PDFs em Massa
Converta uma pasta de PDFs para Markdown, EPUB, Áudio e Índice de IA usando o binário principal:
```bash
./bin/saloppdf data/pdfs output/ --epub --tts --ai --workers 2 --lang latin
```

### 2. Chat Acadêmico (RAG - Escriba Virtual)
Interaja com sua base de conhecimento através do subcomando `chat` integrado ou do binário avulso:
```bash
# Via subcomando integrado:
./bin/saloppdf chat "Qual a doutrina principal ensinada em Romanos 9?"

# Ou via binário avulso do assistente:
./bin/saloppdf-chat "Qual a doutrina principal ensinada em Romanos 9?"
```

### 3. Principais Argumentos da CLI
-   `--cache CACHE`: Define pasta personalizada de cache do MinerU.
-   `--gpu`: Ativa aceleração por GPU para OCR e extração no MinerU.
-   `--cpu`: Força uso de CPU (Padrão).
-   `--epub`: Gera livros no formato EPUB3 com formatação aprimorada.
-   `--tts`: Gera narração em áudio MP3 (TTS com Kokoro).
-   `--ai`: Indexa o conteúdo convertido na base de busca semântica FAISS.
-   `--lang LANG`: Idioma/alfabeto para o OCR do MinerU (`latin`, `pt`, `en`, etc. Padrão: `latin`).
-   `--workers WORKERS`: Número de workers em paralelo para processamento em lote.
-   `--training`: Prepara e gera datasets acadêmicos para fine-tuning local.

---

## 📂 Estrutura do Projeto

-   `bin/`: Binários executáveis da ferramenta (`saloppdf` e `saloppdf-chat`).
-   `cli/`: Pontos de entrada e interfaces de linha de comando (`main.py` e `chat.py`).
-   `core/`: Núcleo de regras globais do sistema, incluindo o Catálogo Universal de Regex (`core/globals/regex_catalog.py`).
-   `lib/`: Motores e componentes de processamento (normalizador, extrator de notas, refinação markdown, TTS, EPUB, RAG).
-   `scripts/`: Scripts auxiliares e de integração organizados por domínio:
    -   `dev/`: Ferramentas de desenvolvimento e servidores de preview.
    -   `integrations/moodle/`: Scripts de integração com o catálogo e sincronização Moodle IRSE.
    -   `llm/`: Scripts de preparação de dados (`llm.c`), treinamento em GPU e pipelines do Kaggle.
-   `tests/`: Suíte completa de testes unitários e testes de regressão acadêmica.
-   `data/` & `output/`: Armazenamento de PDFs de entrada, cache vetorial e publicações geradas.

---

## 🧪 Testes

Execute a suíte de testes unitários e de regressão do projeto:
```bash
uv run --with pytest pytest -v
```

---

## 📄 Licença

Este projeto está licenciado sob a Licença MIT.

---
*Desenvolvido por Heleno Salgado*
