#!/usr/bin/env python3
import os
import sys
import argparse
import time
from pathlib import Path
import ollama

# Adiciona caminhos para importar bibliotecas do projeto
BASE_PROJ_DIR = Path(__file__).parent.parent.absolute()
sys.path.append(str(BASE_PROJ_DIR))

from lib.query_engine import QueryEngine

# Configuração do Modelo no Ollama
MODEL_ID = "gemma3:1b" 

class OllamaBrain:
    def __init__(self, model_id=MODEL_ID):
        self.model_id = model_id
        print(f"[*] [AI] Verificando modelo no Ollama ({model_id})...")
        try:
            ollama.show(model_id)
        except Exception:
            print(f"[*] [AI] Puxando modelo {model_id}...")
            ollama.pull(model_id)

    def generate_answer_stream(self, question, context):
        """Gera resposta via streaming com prompt otimizado para modelos pequenos."""
        
        # Prompt mais direto e "agressivo" para modelos < 1B
        prompt = (
            f"Você é o Escriba do IRSE. Use o CONTEXTO abaixo para responder à PERGUNTA.\n"
            f"Responda de forma curta e objetiva. Cite as obras.\n\n"
            f"CONTEXTO:\n{context}\n\n"
            f"PERGUNTA: {question}\n\n"
            f"RESPOSTA DO ESCRIBA:"
        )

        return ollama.chat(
            model=self.model_id,
            messages=[
                {'role': 'user', 'content': prompt},
            ],
            options={
                'temperature': 0.1,
                'num_thread': 3,
                'num_predict': 400,
            },
            stream=True
        )

def main():
    parser = argparse.ArgumentParser(description="Chat CLI IRSE - Alta Performance")
    parser.add_argument("--output", default="output", help="Pasta com a base de conhecimento")
    parser.add_argument("--model", default=MODEL_ID, help="Modelo a ser usado no Ollama")
    args = parser.parse_args()

    # Motor de busca unificado (rápido em memória)
    start_init = time.time()
    engine = QueryEngine(args.output)
    print(f"[*] [TELEMETRIA] Busca unificada pronta em {time.time() - start_init:.2f}s")
    
    brain = OllamaBrain(model_id=args.model)

    print("\n" + "="*60)
    print(f"🚀 Escriba Virtual IRSE (Ollama: {args.model})")
    print("="*60 + "\n")

    while True:
        try:
            question = input("\n🤔 Pergunta: ").strip()
            if not question or question.lower() in ['sair', 'exit', 'q']: break

            # Medindo a Busca
            start_search = time.time()
            results = engine.search(question, top_k=3)
            search_time = time.time() - start_search
            
            if not results:
                print("    [!] Não encontrei referências relevantes.")
                continue

            context_str = "\n\n".join([f"[{r['book']}] {r['text']}" for r in results])
            
            print(f"📖 Resposta do Escriba ({args.model}):")
            print("-" * 30)
            
            # Streaming para feedback imediato
            start_gen = time.time()
            first_token = True
            
            for chunk in brain.generate_answer_stream(question, context_str):
                if first_token:
                    # Log de tempo até o primeiro caractere aparecer
                    ttft = time.time() - start_gen
                    print(f"    [*] [TELEMETRIA] Busca: {search_time:.2f}s | Latência IA: {ttft:.2f}s\n")
                    first_token = False
                
                content = chunk['message']['content']
                print(content, end='', flush=True)
            
            print(f"\n{'-' * 30}")
            print(f"[*] [TELEMETRIA] Tempo total de geração: {time.time() - start_gen:.2f}s")
            print("📚 Fontes:")
            books = {r['book'].replace('_', ' ') for r in results}
            for book in books:
                print(f"  - {book}")
                    
        except KeyboardInterrupt:
            break

    print("\n👋 Até mais!")

if __name__ == "__main__":
    main()
