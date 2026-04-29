import os
import soundfile as sf
from kokoro import KPipeline
import numpy as np

def test_tts():
    # Texto de teste rico em fonemas do português
    text = """
    O Pedagogo, que é o próprio Cristo, o Verbo eterno e guia espiritual da humanidade, 
    pode ser posto em paralelo com a sabedoria prática descrita por Aristóteles. 
    A virtude ética é uma disposição estável da alma, formada por hábitos corretos.
    """
    
    print("[*] Inicializando Pipeline para Português Brasileiro ('p')...")
    pipeline = KPipeline(lang_code='p') 
    
    # Lista de vozes para testar
    # af = American Female, am = American Male
    # bf = British Female, bm = British Male
    # Algumas vozes 'af' e 'bf' costumam soar melhor em português que outras
    voices = ['af_heart', 'af_bella', 'af_nicole', 'am_adam']
    
    output_dir = "tests/tts_results"
    os.makedirs(output_dir, exist_ok=True)
    
    for voice in voices:
        print(f"[*] Testando voz: {voice}...")
        try:
            generator = pipeline(
                text, 
                voice=voice, 
                speed=1.0, 
                split_pattern=r'\n+'
            )
            
            all_audio = []
            for i, (gs, ps, audio) in enumerate(generator):
                all_audio.append(audio)
            
            if all_audio:
                combined = np.concatenate(all_audio)
                filename = f"{output_dir}/test_p_{voice}.wav"
                sf.write(filename, combined, 24000)
                print(f"    [OK] Gerado: {filename}")
        except Exception as e:
            print(f"    [!] Erro com voz {voice}: {e}")

if __name__ == "__main__":
    test_tts()
