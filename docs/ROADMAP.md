# 🗺️ Roadmap Salop PDF

Status atual: **Ativo - Fase de Produção e Treinamento**

## ✅ Concluído (Fase 1: Infraestrutura)
- [x] Pipeline Modular (Mineru -> Refiner -> EPUB3).
- [x] Extração Inteligente de Notas de Rodapé (FootnoteExtractor).
- [x] Limpeza de Artefatos LaTeX e Normalização Semântica.
- [x] Servidor de Preview Live-Reload com injeção de CSS Acadêmico.
- [x] Binário Global (`saloppdf`) instalável no sistema.

## ✅ Concluído (Fase 2: Multimídia & IA Base)
- [x] Kokoro TTS Oficial com sotaque brasileiro e suporte multi-idioma (Blending).
- [x] Narração MP3 (64kbps) com Pitch Shift e Pausas de Respiração.
- [x] Base de Conhecimento Vetorial (FAISS + Embeddings Multilingue).
- [x] Chat Interativo de Busca Acadêmica (`chat.py`).

## 🚀 Em Progresso (Fase 3: Inteligência Local)
- [ ] Treinamento do Modelo Híbrido (Academic GPT - Baseado no Gemma 3:1b).
- [ ] Implementação de Aproximadores Estáticos para velocidade em CPU.
- [ ] Integração com API Gemini para Refinamento em Massa.

## 📝 Próximos Passos
- [x] Migração de Llama 3.2 para Gemma 3:1b (Melhor performance em materiais acadêmicos).
- [ ] Automatizar Verificação de Sanidade (Notas/OCR).
- [ ] Criar Dashboard de Revisão HITL (Human-in-the-Loop).
- [ ] Refinar Tokenização de termos latinos e gregos no treinamento.
