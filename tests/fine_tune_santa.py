import os
import torch
import numpy as np
import soundfile as sf
from kokoro import KPipeline

def save_audio(audio, filename):
    if audio is not None:
        # Garante que é um array numpy
        if torch.is_tensor(audio):
            audio = audio.cpu().numpy()
        sf.write(filename, audio, 24000)
        print(f"    [OK] Salvo: {filename}")

def fine_tune_santa():
    print("[*] Inicializando Pipeline para Português...")
    pipeline = KPipeline(lang_code='p')
    
    text = "O Pedagogo, que é o próprio Cristo, revela os mistérios da sua doutrina com exata disciplina."
    
    # 1. Carregar os tensores de voz (Kokoro carrega do hub ou cache)
    # No Kokoro oficial, acessamos os tensores via pipeline.voices
    # Se não estiverem carregados, o pipeline carrega ao usar pela primeira vez.
    
    # Vamos primeiro forçar o carregamento
    print("[*] Carregando vozes base...")
    list(pipeline(text, voice='pm_santa', speed=1))
    list(pipeline(text, voice='pm_alex', speed=1))
    
    santa = pipeline.voices['pm_santa']
    alex = pipeline.voices['pm_alex']
    
    output_dir = "tests/santa_tuning"
    os.makedirs(output_dir, exist_ok=True)
    
    # 2. Testar Blends (Misturas)
    # A mistura pode criar uma voz "única" e mais equilibrada
    blends = [
        ("santa_pure", 1.0, 0.0),
        ("santa_alex_70_30", 0.7, 0.3),
        ("santa_alex_50_50", 0.5, 0.5),
    ]
    
    for name, w_santa, w_alex in blends:
        print(f"[*] Gerando com blend: {name} ({w_santa} Santa / {w_alex} Alex)")
        
        # Cria a voz misturada (Interpolação linear de tensores)
        mixed_voice = (santa * w_santa) + (alex * w_alex)
        
        # Testar diferentes velocidades (speed altera a cadência e tom)
        for speed in [0.9, 1.0, 1.1]:
            gen = pipeline(text, voice=mixed_voice, speed=speed)
            
            all_audio = []
            for _, _, audio in gen:
                all_audio.append(audio)
            
            if all_audio:
                combined = np.concatenate(all_audio)
                fname = f"{output_dir}/{name}_s{speed}.wav"
                save_audio(combined, fname)

    # 3. Teste de Manipulação de Fonemas (Avançado)
    print("[*] Teste de ajuste manual de fonemas para 'Pedagogo'...")
    # Às vezes o G2P erra o acento tônico. Podemos forçar.
    # 'pˌedaɡˈoɡʊ' -> original
    custom_phonemes = "O pˌedaɡˈoɡʊ, kˈe u pɾˈɔpɾjʊ kɾˈistʊ." 
    
    gen = pipeline.generate_from_tokens(custom_phonemes, voice=santa, speed=1.0)
    audio = next(gen).audio
    save_audio(audio, f"{output_dir}/santa_custom_phonemes.wav")

if __name__ == "__main__":
    fine_tune_santa()
