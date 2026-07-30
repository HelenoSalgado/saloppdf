import os
import re
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from pydub import AudioSegment
import io
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    from kokoro import KPipeline
except ImportError:
    KPipeline = None

class AudioGenerator:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir).absolute()
        self.audio_root = self.output_dir / "audio"
        self.pipelines = {}
        self.voices = {}
        
    def _init_context(self):
        if not self.pipelines:
            print("[*] [TTS] Inicializando Motores (Alex-Grave)...")
            repo = 'hexgrad/Kokoro-82M'
            self.pipelines['p'] = KPipeline(lang_code='p', repo_id=repo)
            self.pipelines['a'] = KPipeline(lang_code='a', repo_id=repo)
            
            # Carrega Voz do Alex
            list(self.pipelines['p']("init", voice='pm_alex'))
            list(self.pipelines['a']("init", voice='am_michael'))
            
            # Persona: 100% Alex para PT
            self.voices['p'] = self.pipelines['p'].voices['pm_alex']
            # Persona: Michael + Alex para manter identidade no Inglês
            self.voices['a'] = (self.pipelines['a'].voices['am_michael'] * 0.7) + (self.voices['p'] * 0.3)

    def _apply_pitch_shift(self, segment, octaves=-0.15):
        """Torna a voz mais grave sem alterar a velocidade drasticamente."""
        new_sample_rate = int(segment.frame_rate * (2.0 ** octaves))
        shifted_segment = segment._spawn(segment.raw_data, overrides={'frame_rate': new_sample_rate})
        return shifted_segment.set_frame_rate(segment.frame_rate)

    def _preprocess_text(self, text):
        """Adiciona 'pistas de respiração' para o modelo não correr."""
        # 1. Adiciona pausas em listas enumeradas: "1." -> "1. ..."
        text = re.sub(r'(\d+[\.\)])\s+', r'\1 ... ', text)
        # 2. Garante espaço após pontuação forte
        text = text.replace(':', ': ...').replace(';', '; ...')
        return text

    def _detect_chunks(self, text):
        """Divide o texto em sentenças para injetar silêncio entre elas."""
        text = self._preprocess_text(text)
        # Divide por pontuação final, preservando o delimitador
        sentences = re.split(r'([\.\?\!]\s+)', text)
        chunks = []
        for i in range(0, len(sentences)-1, 2):
            s = sentences[i] + (sentences[i+1] if i+1 < len(sentences) else "")
            if not s.strip(): continue
            
            lang = 'p'
            if re.search(r'[a-zA-Z]{15,}', s) and any(word in s.lower() for word in ['the', 'research', 'above', 'was']):
                lang = 'a'
            chunks.append((lang, s))
            
        if not chunks: chunks = [('p', text)]
        return chunks

    def split_into_chapters(self, md_content):
        chapters = []
        raw_parts = re.split(r'^#\s+(.+)$', md_content, flags=re.MULTILINE)
        for i in range(1, len(raw_parts), 2):
            title = raw_parts[i].strip()
            content = raw_parts[i+1].strip()
            if content:
                clean_content = re.sub(r'\[\^\d+\]', '', content)
                clean_content = re.sub(r'!\[\].*?\)', '', clean_content)
                chapters.append({"title": title, "content": clean_content})
        return chapters

    def _process_chapter(self, idx, cap, book_audio_dir):
        safe_title = "".join(c for c in cap['title'] if c.isalnum() or c in (' ', '_')).strip()
        filename = f"{idx+1:02d}_{safe_title}.mp3"
        filepath = book_audio_dir / filename
        if filepath.exists(): return True

        print(f"    [>] {filename}...")
        chunks = self._detect_chunks(cap['content'])
        
        final_segment = AudioSegment.empty()
        short_pause = AudioSegment.silent(duration=800, frame_rate=24000)
        
        for lang, text_chunk in chunks:
            try:
                if self.pipelines.get(lang) is None: continue
                gen = self.pipelines[lang](text_chunk, voice=self.voices[lang], speed=1.05)
                chunk_audio_list = []
                for _, _, audio in gen:
                    chunk_audio_list.append(audio)
                
                if chunk_audio_list:
                    combined = np.concatenate(chunk_audio_list)
                    audio_int16 = (combined * 32767).astype(np.int16)
                    seg = AudioSegment(audio_int16.tobytes(), frame_rate=24000, sample_width=2, channels=1)
                    seg = self._apply_pitch_shift(seg, octaves=-0.06)
                    final_segment += seg + short_pause
            except Exception as e:
                print(f"    [!] Erro em chunk de {filename}: {e}")

        if len(final_segment) > 0:
            final_segment.export(str(filepath), format="mp3", bitrate="64k")
        return True

    def generate(self, book_name, md_content, max_workers=4):
        self._init_context()
        book_audio_dir = self.audio_root / book_name
        book_audio_dir.mkdir(parents=True, exist_ok=True)
        
        chapters = self.split_into_chapters(md_content)
        if not chapters: chapters = [{"title": "Completo", "content": md_content}]

        print(f"[*] [TTS] Gerando Audiobooks (Alex-Grave) para {book_name} em paralelo ({len(chapters)} capítulos)")

        with ThreadPoolExecutor(max_workers=min(max_workers, len(chapters) or 1)) as executor:
            futures = [
                executor.submit(self._process_chapter, idx, cap, book_audio_dir)
                for idx, cap in enumerate(chapters)
            ]
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    print(f"    [!] Erro no capítulo do TTS: {e}")

        return True
