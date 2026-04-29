import os
import struct
import torch
import torch.nn as nn

# Configurações do Salop
@torch.no_grad()
def init_model():
    # Hiperparâmetros
    n_layer = 6
    n_head = 6
    n_embd = 192
    block_size = 256
    vocab_size = 50257 # Padrão GPT-2

    # Criar arquivo de pesos inicial (gpt2_124M.bin)
    # Header v3: [magic, version, block_size, vocab_size, n_layer, n_head, n_embd, padded_vocab_size]
    header = torch.zeros(256, dtype=torch.int32)
    header[0] = 20240326 # Magic number para llm.c
    header[1] = 3        # Version (atualizada para v3)
    header[2] = block_size
    header[3] = vocab_size
    header[4] = n_layer
    header[5] = n_head
    header[6] = n_embd
    header[7] = 50304    # padded_vocab_size (múltiplo de 128)
    
    #vocab_size_actual = header[3].item()
    padded_vocab_size = header[7].item()
    n_layer = header[4].item()
    n_head = header[5].item()
    n_embd = header[6].item()
    block_size = header[2].item()

    # llm.c v3 espera os pesos empilhados:
    # wte, wpe, ln1w, ln1b, qkvw, qkvb, attprojw, attprojb, ln2w, ln2b, fcw, fcb, fcprojw, fcprojb, lnfw, lnfb
    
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
    
    # Salvar
    model_path = "external/llm.c/gpt2_124M.bin"
    print(f"[*] Gerando mente inicial (formato stacked): {model_path}")
    with open(model_path, "wb") as f:
        f.write(header.numpy().tobytes())
        for i, t in enumerate(tensors):
            # No llm.c, pesos são sempre float32
            f.write(t.float().numpy().tobytes())
    print(f"[+] Mente inicial gerada com {len(tensors)} tensores.")

if __name__ == "__main__":
    init_model()
