# 📚 Salop PDF: Conversor Acadêmico & Base de Conhecimento com IA

O **Salop PDF** é uma ferramenta avançada de processamento de documentos projetada para converter PDFs acadêmicos de alta complexidade em formatos modernos e acessíveis (EPUB3, Áudio) e em bases de conhecimento vetoriais para Inteligência Artificial.

Desenvolvido originalmente para o **Instituto Reformado Santo Evangelho (IRSE)**, o projeto utiliza um pipeline modular que garante a preservação de elementos críticos como notas de rodapé, referências bíblicas e terminologia técnica em latim e grego.

---

## ✨ Principais Funcionalidades

-   **Extração de Alta Fidelidade:** Utiliza o motor `MinerU` para converter PDFs complexos em Markdown estruturado, preservando tabelas, fórmulas e formatação.
-   **Refinamento Acadêmico:** Limpeza automática de artefatos de OCR e extração inteligente de notas de rodapé (`FootnoteExtractor`).
-   **Geração de EPUB3:** Criação de e-books com suporte a CSS customizado e metadados ricos.
-   **Multimídia (TTS):** Geração de narrações em áudio usando o motor `Kokoro`, com sotaque brasileiro e suporte a termos técnicos.
-   **Base de Conhecimento IA (RAG):** Indexação vetorial com `FAISS` para buscas semânticas profundas nos materiais processados.
-   **Persona Especializada:** Integração com Ollama (Gemma 3:1b) atuando como o "Escriba Virtual", um assistente acadêmico conciso e erudito.

---

## 🛠️ Tecnologias Utilizadas

-   **Linguagem:** Python 3.11+
-   **Extração:** [MinerU](https://github.com/opendatalab/MinerU)
-   **IA/LLM:** [Ollama](https://ollama.com/) (Gemma 3:1b / Gemma 3-Agente)
-   **Busca Vetorial:** FAISS & Sentence-Transformers
-   **TTS:** Kokoro (via `lib.audio_generator`)
-   **Ambiente:** UV (Gerenciamento de pacotes e workspace)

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

2.  **Execute o script de configuração:**
    ```bash
    chmod +x setup.sh
    ./setup.sh
    ```
    *Este script criará a estrutura de pastas, configurará o ambiente virtual e baixará os modelos de IA necessários.*

---

## 📖 Uso

### 1. Processamento de PDFs em Massa
Converta uma pasta de PDFs para Markdown, EPUB, Áudio e Índice de IA:
```bash
./bin/saloppdf data/pdfs output/ --epub --tts --ai
```

### 2. Chat Acadêmico (RAG)
Interaja com sua base de conhecimento usando o Escriba Virtual:
```bash
python3 chat.py
```

### 3. Argumentos da CLI
-   `--gpu`: Usa aceleração por hardware para extração do MinerU.
-   `--epub`: Gera arquivos `.epub`.
-   `--tts`: Gera narração em `.mp3`.
-   `--ai`: Indexa o conteúdo para busca semântica.
-   `--training`: Prepara dados para fine-tuning local.

---

## 📂 Estrutura do Projeto

-   `bin/`: Binários executáveis do sistema.
-   `lib/`: Core do projeto (motores de extração, TTS, indexadores).
-   `data/`: Armazenamento de PDFs brutos e bases de conhecimento.
-   `output/`: Resultados do processamento (Ebooks, Markdown, Metadados).
-   `docs/`: Especificações técnicas e Roadmap.
-   `training/`: Scripts e datasets para treinamento de modelos de linguagem.

---

## 📄 Licença

Este projeto está licenciado sob a Licença MIT.

---
*Desenvolvido por Heleno Salgado*
