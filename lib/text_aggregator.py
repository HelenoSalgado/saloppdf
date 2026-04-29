import os
from pathlib import Path

class TextAggregator:
    def __init__(self, output_dir):
        self.md_dir = Path(output_dir).absolute() / "markdown"
        self.training_file = Path(output_dir).absolute() / "training_data.txt"

    def aggregate(self):
        """Coleta todos os arquivos .md e une em um único training_data.txt."""
        print(f"[*] [AI] Agregando textos de {self.md_dir} para treinamento...")
        
        all_text = []
        md_files = list(self.md_dir.glob("*.md"))
        
        if not md_files:
            print("[!] Nenhum arquivo Markdown encontrado para agregar.")
            return False

        for md_file in md_files:
            try:
                content = md_file.read_text(encoding='utf-8')
                # Remove caminhos de imagem e marcas de nota de rodapé para limpar o dataset
                content = os.linesep.join([line for line in content.splitlines() if "![](" not in line])
                all_text.append(content)
            except Exception as e:
                print(f"    [!] Erro ao ler {md_file.name}: {e}")

        # Une tudo com separadores de documento
        final_dataset = "\n\n<|endoftext|>\n\n".join(all_text)
        self.training_file.write_text(final_dataset, encoding='utf-8')
        
        print(f"    [OK] Dataset de treinamento criado: {self.training_file} ({len(final_dataset)} caracteres)")
        return True
