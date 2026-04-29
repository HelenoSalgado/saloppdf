import json
import sqlite3
from pathlib import Path
from lib.extraction.db_manager import DatabaseManager
from lib.extraction.decoder import BinaryDecoder
from lib.extraction.parsers import BinaryStreamParser, EntryFormatter

class ExtractionOrchestrator:
    def __init__(self, data_dir, output_file):
        self.data_dir = Path(data_dir)
        self.output_file = Path(output_file)
        self.decoder = BinaryDecoder()
        self.stream_parser = BinaryStreamParser()
        self.formatter = EntryFormatter()

    def process_all(self):
        all_entries = []
        files = list(self.data_dir.glob("*.twm"))
        
        print(f"🚀 Iniciando extração modular de {len(files)} obras (Nível: Entidades/Bytes).")

        for f in files:
            source = f.stem.split('.')[0]
            db = DatabaseManager(str(f))
            
            try:
                db.connect()
                tables = db.get_tables()
                
                # Estratégia A: Dicionários
                if 'topics' in tables and 'content' in tables:
                    data = db.fetch_dictionary_data()
                    for term, blob in data:
                        raw_bytes = self.decoder.get_stream(blob)
                        clean_text = self.stream_parser.extract_text(raw_bytes)
                        
                        if len(clean_text) > 20:
                            # Decodifica o termo (sujeito) a nível de bytes também
                            term_str = term.decode('cp1252', errors='replace') if isinstance(term, bytes) else str(term)
                            all_entries.append(self.formatter.dictionary(source, term_str, clean_text))
                            
                # Estratégia B: Comentários
                elif 'content' in tables:
                    data = db.fetch_commentary_data()
                    for rid, blob in data:
                        raw_bytes = self.decoder.get_stream(blob)
                        clean_text = self.stream_parser.extract_text(raw_bytes)
                        
                        if len(clean_text) > 20:
                            all_entries.append(self.formatter.commentary(source, rid, clean_text))
                
                print(f"  [+] {source}: {len(all_entries)} registros acumulados.")
                db.disconnect()
                
            except Exception as e:
                print(f"  [!] Falha ao processar {source}: {e}")

        # Exportação Final JSONL
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.output_file, 'w', encoding='utf-8') as f:
            for entry in all_entries:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
                
        print(f"\n💎 PLENITUDE ALCANÇADA: {len(all_entries)} registros extraídos em {self.output_file}")

if __name__ == "__main__":
    orchestrator = ExtractionOrchestrator("data", "training/datasets/perfect_academic_knowledge.jsonl")
    orchestrator.process_all()
