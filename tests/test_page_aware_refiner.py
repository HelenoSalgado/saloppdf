import json
import re
from pathlib import Path

import pytest

from lib.markdown_refiner import MarkdownRefiner
from lib.page_aware_refiner import PageAwareMarkdownRefiner

CACHE_AUTO_DIR = Path(
    "output/.mineru_cache/O DESTINO ETERNO DOS BEBÊS QUE MORREM PRECOCEMENTE E DAS PESSOAS COM DEFICIÊNCIA INTELECTUAL SEVERA/auto"
)


@pytest.mark.skipif(not CACHE_AUTO_DIR.exists(), reason="Cache local do MinerU ausente neste ambiente")
def test_page_aware_refiner_on_real_mineru_cache(tmp_path: Path) -> None:
    assert CACHE_AUTO_DIR.exists(), f"Diretório ausente: {CACHE_AUTO_DIR}"

    refiner = MarkdownRefiner(output_dir=tmp_path)
    doc = refiner.refine_page_aware(
        book_name="O DESTINO ETERNO",
        mineru_auto_dir=CACHE_AUTO_DIR,
        contenthash="a" * 40,
        write_outputs=True,
    )

    assert doc.contenthash == "a" * 40
    assert doc.page_count >= 50
    markers = [int(m) for m in re.findall(r"<!--\s*page:\s*(\d+)\s*-->", doc.markdown)]
    assert markers[0] == 1
    assert markers == sorted(markers)
    assert len(doc.pages) >= 50
    assert len(doc.chunks) > len(doc.pages)
    assert all(1 <= c.page_start <= c.page_end <= doc.page_count for c in doc.chunks)

    # Notas de rodapé e referências bíblicas preservadas corretamente
    assert "1" in doc.footnotes
    assert "doi.org/10.5281/zenodo.21684711" in doc.footnotes["1"]
    assert "[^1]" in doc.markdown
    assert "Salmos 8:2" in doc.markdown

    # Saídas gravadas por contenthash
    assert (tmp_path / "markdown" / f"{'a' * 40}.md").is_file()
    saved_json = json.loads((tmp_path / "json" / f"{'a' * 40}.json").read_text(encoding="utf-8"))
    assert saved_json["pipeline_version"] == "saloppdf-v2.1"


def test_page_aware_dehyphenation_and_bible_protection(tmp_path: Path) -> None:
    middle_data = {
        "pdf_info": [
            {
                "page_idx": 0,
                "para_blocks": [
                    {
                        "type": "title",
                        "lines": [{"spans": [{"content": "A  P R E D E S T I N A Ç Ã O"}]}],
                    },
                    {
                        "type": "text",
                        "lines": [
                            {
                                "spans": [
                                    {
                                        "content": (
                                            "Conforme João 3:16 e Romanos 9:11, a doutrina da pre-"
                                        )
                                    }
                                ]
                            }
                        ],
                    },
                ],
                "discarded_blocks": [],
            },
            {
                "page_idx": 1,
                "para_blocks": [
                    {
                        "type": "text",
                        "lines": [
                            {
                                "spans": [
                                    {
                                        "content": (
                                            "destinação é bíblica1. E em Salmos 119:105 temos luz."
                                        )
                                    }
                                ]
                            }
                        ],
                    }
                ],
                "discarded_blocks": [
                    {
                        "type": "discarded",
                        "lines": [{"spans": [{"content": "1 Confissão de Westminster, cap. III."}]}],
                    }
                ],
            },
        ]
    }
    (tmp_path / "doc_middle.json").write_text(json.dumps(middle_data), encoding="utf-8")

    refiner = PageAwareMarkdownRefiner()
    doc = refiner.refine_mineru_dir("Predestinação", tmp_path, contenthash="b" * 40)

    # Deshifenização entre páginas sem espaço extra e nota preservada
    assert "predestinação" in doc.markdown
    assert "é bíblica[^1]." in doc.markdown
    assert "pre destinação" not in doc.markdown
    assert "# A PREDESTINAÇÃO" in doc.markdown
    # Referências bíblicas intactas
    assert "João 3:16" in doc.markdown
    assert "Romanos 9:11" in doc.markdown
    assert "Salmos 119:105" in doc.markdown
    assert doc.footnotes["1"] == "Confissão de Westminster, cap. III."
    assert [p.page for p in doc.pages] == [1, 2]


def test_refine_from_pages_pymupdf_mode() -> None:
    refiner = PageAwareMarkdownRefiner()
    doc = refiner.refine_from_pages(
        [
            (1, "# A GRAÇA SOBERANA\n\nA doutri-\nna reformada ensina Rm ~ 3 . 24."),
            (2, "“Porque pela graça sois salvos” (Efésios 2:8)."),
        ],
        title="Graça Soberana",
        contenthash="c" * 40,
    )
    assert doc.page_count == 2
    assert "<!-- page: 1 -->" in doc.markdown
    assert "<!-- page: 2 -->" in doc.markdown
    assert "doutrina reformada" in doc.markdown
    assert "Rm 3.24" in doc.markdown
    assert "Efésios 2:8" in doc.markdown
