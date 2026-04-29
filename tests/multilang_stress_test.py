import os
import torch
import numpy as np
import soundfile as sf
from kokoro import KPipeline

def test_multilang():
    print("[*] Inicializando Pipeline para Teste Multi-idioma...")
    pipeline = KPipeline(lang_code='p') # Base em Português
    
    # Texto com termos acadêmicos mesclados
    text = """
    A virtude ética, ou aretē, é uma disposição estável da alma, a héxis. 
    Aristóteles enfatiza a sabedoria prática, conhecida como phronēsis.
    Devemos analisar o texto mutatis mutandis, levando o argumento ad infinitum.
    No contexto de academic research, o pesquisador inicia como uma tabula rasa.
    Como diria o autor: The sky above the port was the color of television.
    """
    
    # Prepara o Blend 50/50 Santa/Alex
    print("[*] Criando Blend Santa/Alex 50/50...")
    # Força carga
    list(pipeline("carregar", voice='pm_santa'))
    list(pipeline("carregar", voice='pm_alex'))
    
    santa = pipeline.voices['pm_santa']
    alex = pipeline.voices['pm_alex']
    mixed_voice = (santa * 0.5) + (alex * 0.5)
    
    output_dir = "tests/multilang_test"
    os.makedirs(output_dir, exist_ok=True)
    
    # Teste 1: Tudo em Português (deixa o Kokoro tentar os fonemas estrangeiros)
    print("[*] Gerando amostra (Mono-idioma PT)...")
    gen = pipeline(text, voice=mixed_voice, speed=0.9)
    all_audio = []
    for _, _, audio in gen:
        all_audio.append(audio)
    
    if all_audio:
        sf.write(f"{output_dir}/multilang_mono_pt.wav", np.concatenate(all_audio), 24000)
        print(f"    [OK] Salvo: {output_dir}/multilang_mono_pt.wav")

    # Teste 2: Tentativa de Code-Switching Manual (Simulação)
    # Se o primeiro teste falhar, aqui testaremos se mudar o lang_code melhora
    print("[*] Gerando amostra (Simulação Code-Switching para Inglês no final)...")
    # (Apenas para ver se o pipeline suporta troca rápida)
    en_pipeline = KPipeline(lang_code='a')
    en_text = "The sky above the port was the color of television."
    # Usamos uma voz americana para o trecho em inglês
    en_gen = en_pipeline(en_text, voice='af_heart', speed=0.9)
    en_audio = next(en_gen).audio
    sf.write(f"{output_dir}/english_native_test.wav", en_audio, 24000)

if __name__ == "__main__":
    test_multilang()
