import pytest
from lib.heading_organizer import HeadingOrganizer

def test_heading_organizer_fix_spaced_letters():
    organizer = HeadingOrganizer()

    assert organizer.fix_spaced_letters("C A P Í T U L O  I") == "CAPÍTULO I"
    assert organizer.fix_spaced_letters("Í N D I C E") == "ÍNDICE"
    assert organizer.fix_spaced_letters("P R E F Á C I O  À  1ª  E D I Ç Ã O") == "PREFÁCIO À 1ª EDIÇÃO"
    assert organizer.fix_spaced_letters("P R E F Á C I O  À  2 ^ a  E D I Ç Ã O") == "PREFÁCIO À 2ª EDIÇÃO"
    assert organizer.fix_spaced_letters("C A R T A  A O  R E I  F R A N C I S C O  I") == "CARTA AO REI FRANCISCO I"

def test_heading_organizer_chapter_fusion_and_hierarchy():
    organizer = HeadingOrganizer()

    input_md = (
        "# As Institutas da Religião Cristã\n\n"
        "# ÍNDICE\n\n"
        "# PREFÁCIO À 1ª EDIÇÃO\n\n"
        "# CAPÍTULO I\n\n"
        "# O CONHECIMENTO DE DEUS E O CONHECIMENTO DE NÓS MESMOS\n\n"
        "# 1. O CONHECIMENTO DE NÓS MESMOS NOS CONDUZ A DEUS\n\n"
        "Texto da seção um.\n\n"
        "# 2. O CONHECIMENTO DE DEUS NOS LEVA AO AUTOCONHECIMENTO\n\n"
        "Texto da seção dois."
    )

    expected_md = (
        "# As Institutas da Religião Cristã\n\n"
        "## ÍNDICE\n\n"
        "## PREFÁCIO À 1ª EDIÇÃO\n\n"
        "## CAPÍTULO I — O CONHECIMENTO DE DEUS E O CONHECIMENTO DE NÓS MESMOS\n\n"
        "### 1. O CONHECIMENTO DE NÓS MESMOS NOS CONDUZ A DEUS\n\n"
        "Texto da seção um.\n\n"
        "### 2. O CONHECIMENTO DE DEUS NOS LEVA AO AUTOCONHECIMENTO\n\n"
        "Texto da seção dois."
    )

    res = organizer.process(input_md)
    assert res == expected_md

def test_heading_organizer_numbered_subsections():
    organizer = HeadingOrganizer()

    input_md = (
        "# Documento de Teste\n\n"
        "## CAPÍTULO V\n\n"
        "# 1. DOUTRINA GERAL\n\n"
        "# 1.1 Primeira Subdivisão\n\n"
        "Texto explicativo."
    )

    res = organizer.process(input_md)
    assert "# Documento de Teste" in res
    assert "## CAPÍTULO V" in res
    assert "### 1. DOUTRINA GERAL" in res
    assert "#### 1.1 Primeira Subdivisão" in res

