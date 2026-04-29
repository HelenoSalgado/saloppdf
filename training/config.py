# training/config.py
import torch

# --- Model Configuration ---
VOCAB_SIZE = 50304  # Vocabulário padrão do GPT-2
N_LAYER = 6         # Aumentado de 4 para 6 para melhor profundidade
N_HEAD = 6          # Aumentado de 4 para 6
N_EMBD = 192        # Aumentado de 128 para 192
BLOCK_SIZE = 256    # Aumentado de 128 para 256 (janela de contexto maior)
DROPOUT = 0.1

# --- Approximator MLP Configuration ---
MLP_APPROX_HIDDEN_DIM = 32 # Mantido, mas não será usado se LAYERS_TO_REPLACE estiver vazio

# --- Training Configuration ---
BATCH_SIZE = 12     # Aumentado levemente para melhor gradiente
LEARNING_RATE = 3e-4 # Reduzido para maior estabilidade em modelo maior
MAX_ITERS = 5000    # Aumentado de 1000 para 5000 para aprendizado real
EVAL_INTERVAL = 200 # Intervalo de avaliação
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'

# --- Hybrid Configuration ---
# Deixamos vazio para usar 100% de Atenção Real (Superior ao modelo híbrido)
LAYERS_TO_REPLACE = [] 

# --- Paths ---
import os
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAINING_DATA_PATH = os.path.join(BASE_DIR, 'output', 'training_data.txt')
BASE_MODEL_PATH = os.path.join(BASE_DIR, 'training', 'academic_gpt_base.pt')
APPROXIMATOR_DATA_PATH = os.path.join(BASE_DIR, 'training', 'approx_data.pt')
