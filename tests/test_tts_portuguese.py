import os
import soundfile as sf
from kokoro import KPipeline
import numpy as np

def test_portuguese_voices():
    text = """
    O Pedagogo, que é o próprio Cristo, o Verbo eterno e guia espiritual da humanidade, 
    pode ser posto em paralelo com a sabedoria prática descrita por Aristóteles. 
    A virtude ética é uma disposição estável da alma, formada por hábitos corretos.
    """
    
    print("[*] Inicializando Pipeline para Português Brasileiro ('p')...")
    pipeline = KPipeline(lang_code='p') 
    
    # Vozes específicas para Português encontradas no repositório
    voices = ['pf_dora', 'pm_alex', 'pm_santa']
    
    output_dir = "tests/tts_results_pt"
    os.makedirs(output_dir, exist_ok=True)
    
    for voice in voices:
        print(f"[*] Testando voz brasileira: {voice}...")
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
                filename = f"{output_dir}/test_{voice}.wav"
                sf.write(filename, combined, 24000)
                print(f"    [OK] Gerado: {filename}")
        except Exception as e:
            print(f"    [!] Erro com voz {voice}: {e}")

if __name__ == "__main__":
    test_portuguese_voices()
