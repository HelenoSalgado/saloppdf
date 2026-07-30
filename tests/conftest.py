import pytest
from pathlib import Path

@pytest.fixture
def sample_pdf_name():
    return "Teologia_Reformada_Vol_01"

@pytest.fixture
def sample_markdown_text():
    return """# Capítulo 1: O Pedagogo

O Pedagogo, que é o próprio Cristo, revela os mistérios da sua doutrina com exata disciplina.
A palavra1 deve ser explicada no contexto bíblico de Rm ~ 1 5 . 4 e também na inerrância da Escritura.

O símbolo \\equiv indica equivalência e a fórmula \\alpha \\to \\omega representa o início e o fim.
"""

@pytest.fixture
def sample_discarded_notes():
    return [
        "[1] O termo grego Paidagogos indica o condutor de crianças à verdade.",
        "www.irse.com.br - Instituto Reformado Santo Evangelho",
        "Página 12"
    ]

@pytest.fixture
def temp_output_dir(tmp_path):
    out = tmp_path / "output"
    out.mkdir(parents=True, exist_ok=True)
    return out
