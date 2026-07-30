import os
import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    BitsAndBytesConfig,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTTrainer
from pathlib import Path

# --- CONFIGURAÇÕES ---
MODEL_ID = "google/gemma-3-1b" 
DATASET_PATH = "/kaggle/input/datasets/saloppdf-data/training_data.jsonl"
# Fallback para o caminho do dataset no Kaggle
if not os.path.exists(DATASET_PATH):
    dataset_search = list(Path("/kaggle/input").glob("**/training_data.jsonl"))
    if dataset_search:
        DATASET_PATH = str(dataset_search[0])

OUTPUT_DIR = "/kaggle/working/gemma-salop-ft"

def train():
    print("\n" + "="*60)
    print(f"🚀 TREINAMENTO DUAL-GPU (2x T4 15GB) EM EXECUÇÃO")
    print(f"[*] Modelo: {MODEL_ID}")
    print("="*60)

    # 1. Configuração de BitsAndBytes (4-bit Otimizado para T4)
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )

    # 2. Carregar Tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    # 3. Carregar Modelo com Distribuição Automática (Multi-GPU)
    # O device_map="auto" distribuirá as camadas entre as duas GPUs T4 (30GB total)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        quantization_config=bnb_config,
        device_map="auto",
        torch_dtype=torch.bfloat16,
        trust_remote_code=True
    )
    
    model = prepare_model_for_kbit_training(model)

    # 4. Configuração do LoRA (Low-Rank Adaptation)
    peft_config = LoraConfig(
        r=32, # Aumentado para melhor capacidade expressiva
        lora_alpha=64,
        target_modules=["q_proj", "v_proj", "k_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )
    
    model = get_peft_model(model, peft_config)
    print(f"[*] Parâmetros Treináveis:")
    model.print_trainable_parameters()

    # 5. Carregar Dataset
    if not os.path.exists(DATASET_PATH):
        print(f"[!] ERRO: Dataset não encontrado em {DATASET_PATH}")
        return

    dataset = load_dataset("json", data_files=DATASET_PATH, split="train")
    print(f"[*] Dataset carregado: {len(dataset)} exemplos.")

    # 6. Configurações de Treino (Otimizadas para 2x T4)
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        num_train_epochs=3,
        per_device_train_batch_size=4, # Batch por GPU, total = 8
        gradient_accumulation_steps=4, 
        optim="paged_adamw_32bit",
        save_steps=100,
        logging_steps=10,
        learning_rate=2e-4,
        weight_decay=0.01,
        bf16=True, # T4 suporta BF16 para treinamento estável
        max_grad_norm=0.3,
        warmup_ratio=0.03,
        lr_scheduler_type="cosine",
        report_to="none",
        gradient_checkpointing=True, # Economia drástica de VRAM
        ddp_find_unused_parameters=False
    )

    # 7. Inicializar Trainer (SFT)
    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=2048, # Aumentado aproveitando o paralelismo
        tokenizer=tokenizer,
        args=training_args,
    )

    # 8. Executar Treino
    print("\n" + "="*60)
    print("🔥 INICIANDO O PROCESSO DE TREINAMENTO...")
    print("="*60)
    trainer.train()

    # 9. Salvar Resultado (Adaptadores LoRA)
    trainer.model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print(f"\n✅ TREINAMENTO CONCLUÍDO! Adaptadores salvos em {OUTPUT_DIR}")

if __name__ == "__main__":
    train()
