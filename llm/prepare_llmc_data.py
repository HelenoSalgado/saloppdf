import os
import struct
import tiktoken
import numpy as np
import json

# Caminhos
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, 'training', 'datasets', 'academic_training_v1.jsonl')
OUTPUT_DIR = os.path.join(BASE_DIR, 'external', 'llm.c', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def write_bin(filename, tokens, is_val=False):
    # Header do llm.c (256 * 4 bytes = 1024 bytes)
    header = [0] * 256
    header[0] = 20240520 # Magic number atualizado
    header[1] = 1         # Version
    header[2] = len(tokens)
    
    with open(filename, 'wb') as f:
        # Escreve o header (i32)
        f.write(struct.pack('256i', *header))
        # Escreve os tokens (u16)
        tokens_u16 = np.array(tokens, dtype=np.uint16)
        f.write(tokens_u16.tobytes())

print(f"[*] Lendo dataset JSONL: {INPUT_FILE}")
full_text = ""
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    for line in f:
        data = json.loads(line)
        # Extrai instrução e resposta para formar o texto de treino
        full_text += f"<|im_start|>user\n{data['instruction']}<|im_end|>\n<|im_start|>assistant\n{data['response']}<|im_end|>\n"

enc = tiktoken.get_encoding("gpt2")
tokens = enc.encode_ordinary(full_text)
print(f"[*] Total de tokens: {len(tokens)}")

# Split 90/10
n = int(0.9 * len(tokens))
train_tokens = tokens[:n]
val_tokens = tokens[n:]

print(f"[*] Salvando binários em {OUTPUT_DIR}...")
write_bin(os.path.join(OUTPUT_DIR, 'salop_train.bin'), train_tokens, is_val=False)
write_bin(os.path.join(OUTPUT_DIR, 'salop_val.bin'), val_tokens, is_val=True)
print("[+] Conversão concluída.")
