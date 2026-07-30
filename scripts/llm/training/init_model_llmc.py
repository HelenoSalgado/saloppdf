import os
import torch
import numpy as np

# Configurações Salop-GPT-Base (Otimizado para CPU + Inteligência)
def init_model():
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    MODEL_PATH = os.path.join(BASE_DIR, "external", "llm.c", "gpt2_124M.bin")
    
    # NOVOS PARÂMETROS (Upgrade de Inteligência)
    n_layer = 12       # Dobrado (Mais profundidade)
    n_head = 12        # Dobrado (Melhor atenção)
    n_embd = 384       # Dobrado (Mais representação)
    block_size = 512   # Dobrado (Melhor para PDFs/Contexto)
    vocab_size = 50257

    header = torch.zeros(256, dtype=torch.int32)
    header[0] = 20240326
    header[1] = 3
    header[2] = block_size
    header[3] = vocab_size
    header[4] = n_layer
    header[5] = n_head
    header[6] = n_embd
    header[7] = 50304 # Padded
    
    padded_vocab_size = header[7].item()

    def gen_tensor(shape):
        return torch.randn(*shape) * 0.02

    tensors = []
    tensors.append(gen_tensor((padded_vocab_size, n_embd))) # wte
    tensors.append(gen_tensor((block_size, n_embd)))       # wpe
    tensors.append(torch.ones(n_layer, n_embd))            # ln1w
    tensors.append(torch.zeros(n_layer, n_embd))           # ln1b
    tensors.append(gen_tensor((n_layer, 3 * n_embd, n_embd))) # qkvw
    tensors.append(torch.zeros(n_layer, 3 * n_embd))          # qkvb
    tensors.append(gen_tensor((n_layer, n_embd, n_embd)))     # attprojw
    tensors.append(torch.zeros(n_layer, n_embd))              # attprojb
    tensors.append(torch.ones(n_layer, n_embd))            # ln2w
    tensors.append(torch.zeros(n_layer, n_embd))           # ln2b
    tensors.append(gen_tensor((n_layer, 4 * n_embd, n_embd))) # fcw
    tensors.append(torch.zeros(n_layer, 4 * n_embd))          # fcb
    tensors.append(gen_tensor((n_layer, n_embd, 4 * n_embd))) # fcprojw
    tensors.append(torch.zeros(n_layer, n_embd))              # fcprojb
    tensors.append(torch.ones(n_embd))                     # lnfw
    tensors.append(torch.zeros(n_embd))                    # lnfb
    
    print(f"[*] Gerando Salop-GPT-Base (aprox 45M params): {MODEL_PATH}")
    with open(MODEL_PATH, "wb") as f:
        f.write(header.numpy().tobytes())
        for t in tensors:
            f.write(t.float().numpy().tobytes())
    print(f"[+] Modelo Base pronto para receber os dados dos PDFs.")

if __name__ == "__main__":
    init_model()
