import json
import re
import collections
from pathlib import Path

# Dicionário de 100 Palavras-Chave de Filosofia e Teologia com 10 termos relacionados cada
KEYWORDS_BASE = {
    "Trindade": ["Pai", "Filho", "Espírito Santo", "Divindade", "Unidade", "Essência", "Substância", "Pessoa", "Hipóstase", "Triunidade"],
    "Graça": ["Favor", "Misericórdia", "Imerecido", "Benevolência", "Redenção", "Sola Gratia", "Eleição", "Salvação", "Perdão", "Gratuidade"],
    "Justificação": ["Justiça", "Imputação", "Fé", "Tribunal", "Absolvição", "Mérito", "Cristo", "Propiciação", "Declaração", "Retidão"],
    "Santificação": ["Santidade", "Pureza", "Consagração", "Espírito", "Crescimento", "Obediência", "Imagem", "Perfeição", "Piedade", "Virtude"],
    "Escatologia": ["Fim dos tempos", "Parusia", "Ressurreição", "Juízo", "Apocalipse", "Milênio", "Esperança", "Glória", "Céu", "Inferno"],
    "Hermenêutica": ["Exegese", "Interpretação", "Texto", "Contexto", "Sentido", "Significado", "Crítica", "Comentário", "Linguagem", "Verdade"],
    "Soteriologia": ["Salvação", "Expiação", "Regeneração", "Conversão", "Adoção", "Perseverança", "Soberania", "Vocação", "Glória", "Evangelho"],
    "Eclesiologia": ["Igreja", "Corpo", "Comunhão", "Liderança", "Ministério", "Culto", "Sacramentos", "Disciplina", "Membros", "Ofícios"],
    "Cristologia": ["Jesus", "Messias", "Encarnação", "Logos", "Natureza", "Humilhação", "Exaltação", "Redentor", "Mediador", "Divino"],
    "Pneumatologia": ["Espírito", "Consolador", "Dons", "Frutos", "Guia", "Unção", "Presença", "Inabitação", "Poder", "Testemunho"],
    "Antropologia": ["Homem", "Humanidade", "Criação", "Imagem de Deus", "Queda", "Pecado", "Alma", "Corpo", "Vontade", "Natureza"],
    "Metafísica": ["Ser", "Ontologia", "Realidade", "Existência", "Causa", "Primeiro", "Absoluto", "Transcendência", "Substância", "Forma"],
    "Epistemologia": ["Conhecimento", "Razão", "Lógica", "Certeza", "Evidência", "Percepção", "Inteligência", "Cognição", "Método", "Dúvida"],
    "Ética": ["Moral", "Virtude", "Bem", "Dever", "Valor", "Conduta", "Justiça", "Lei", "Liberdade", "Responsabilidade"],
    "Providência": ["Governo", "Cuidado", "Preservação", "Soberania", "Decreto", "Vontade", "Ordem", "Finalidade", "Sustentação", "Concerto"],
    "Aliança": ["Pacto", "Promessa", "Testamento", "Vínculo", "Fidelidade", "Sangue", "Juramento", "Signo", "Selo", "Relação"],
    "Apologética": ["Defesa", "Razão", "Argumento", "Fé", "Prova", "Verdade", "Diálogo", "Refutação", "Evidência", "Lógica"],
    "Provérbios": ["Sabedoria", "Instrução", "Conselho", "Entendimento", "Prudência", "Temor", "Conhecimento", "Justiça", "Eqüidade", "Verdade"],
    "Existencialismo": ["Existência", "Liberdade", "Angústia", "Escolha", "Autenticidade", "Subjetividade", "Nada", "Ser", "Sentido", "Absurdo"],
    "Lógica": ["Raciocínio", "Silogismo", "Premissa", "Conclusão", "Validade", "Argumentação", "Demonstração", "Sentença", "Proposição", "Juízo"],
    "Teodicéia": ["Mal", "Justiça de Deus", "Sofrimento", "Provido", "Permissão", "Defesa", "Razão", "Bondade", "Problema", "Explicação"],
    "Escolástica": ["Razão", "Fé", "Universidade", "Tomismo", "Argumento", "Disputa", "Suma", "Silogismo", "Lógica", "Sistemática"],
    "Patrística": ["Pais", "Tradição", "Dogma", "Concílio", "Ortodoxia", "Agostinho", "Doutrina", "Unidade", "História", "Fundamento"],
    "Reforma": ["Protestantismo", "Lutero", "Calvino", "Sola", "Escritura", "Fé", "Renovação", "História", "Doutrina", "Mudança"],
    "Calvinismo": ["Soberania", "Eleição", "Predestinação", "TULIP", "Depravação", "Graça", "Sola", "Institutas", "Pacto", "Glória"],
    "Arminianismo": ["Livre-arbítrio", "Escolha", "Preveniência", "Condicional", "Resistência", "Responsabilidade", "Remonstrância", "Queda", "Vontade", "Humano"],
    "Liturgia": ["Culto", "Rito", "Adoração", "Ordem", "Celebração", "Palavra", "Sacramento", "Oração", "Hino", "Símbolo"],
    "Sacramentos": ["Batismo", "Ceia", "Sinal", "Selo", "Meio", "Graça", "Comunhão", "Memória", "União", "Presença"],
    "Batismo": ["Água", "Sinal", "Pacto", "Novo", "Iniciação", "Promessa", "Limpeza", "Filiação", "Igreja", "Fé"],
    "Ceia": ["Pão", "Vinho", "Corpo", "Sangue", "Memória", "Comunhão", "Sacrifício", "Cristo", "Pacto", "Aliança"],
    "Pecado": ["Transgressão", "Iniqüidade", "Queda", "Depravação", "Morte", "Rebelião", "Culpa", "Natureza", "Ofensa", "Maldade"],
    "Morte": ["Fim", "Separação", "Passagem", "Destino", "Eternidade", "Juízo", "Sono", "Vida", "Alma", "Transição"],
    "Ressurreição": ["Vida", "Corpo", "Vitória", "Cristo", "Novo", "Futuro", "Esperança", "Transformação", "Imortalidade", "Glória"],
    "Paraíso": ["Céu", "Glória", "Presença", "Paz", "Descanso", "Alegria", "Reino", "Eternidade", "Visão", "Beatitude"],
    "Inferno": ["Juízo", "Punição", "Trevas", "Separação", "Justiça", "Geena", "Tormento", "Fogo", "Eterno", "Condenação"],
    "Anjos": ["Mensageiros", "Espíritos", "Poder", "Serviço", "Glória", "Hierarquia", "Guerra", "Proteção", "Presença", "Louvor"],
    "Demônios": ["Queda", "Mal", "Espíritos", "Tentação", "Guerra", "Inimigo", "Trevas", "Engano", "Poder", "Maldade"],
    "Oração": ["Petição", "Intercessão", "Comunhão", "Súplica", "Clamor", "Voz", "Coração", "Espírito", "Acesso", "Diálogo"],
    "Fé": ["Confiança", "Certeza", "Convicção", "Acreditar", "Dom", "Obediência", "Visão", "Substância", "Prova", "Fidelidade"],
    "Arrependimento": ["Mudança", "Conversão", "Confissão", "Choro", "Remorso", "Volta", "Novo", "Caminho", "Pecado", "Perdão"],
    "Regeneração": ["Novo", "Nascimento", "Vida", "Espírito", "Mudança", "Coração", "Obra", "Graça", "Soteriologia", "Milagre"],
    "Adoção": ["Filho", "Herança", "Família", "Pai", "Privilégio", "Direito", "Acesso", "Espírito", "Amor", "Relação"],
    "Glorificação": ["Fim", "Glória", "Perfeição", "Céu", "Corpo", "Luz", "Imagem", "Presença", "Eternidade", "Triunfo"],
    "Lei": ["Mandamento", "Vontade", "Regra", "Justiça", "Preceito", "Antigo", "Moral", "Cerimonial", "Civil", "Palavra"],
    "Evangelho": ["Boa", "Notícia", "Cristo", "Poder", "Mensagem", "Salvação", "Fé", "Graça", "Verdade", "Pregação"],
    "Pregação": ["Palavra", "Sermão", "Homilética", "Voz", "Mensagem", "Ensino", "Exposição", "Proclamação", "Verdade", "Unção"],
    "Sabedoria": ["Prudência", "Temor", "Conhecimento", "Vida", "Verdade", "Ato", "Decisão", "Discernimento", "Virtude", "Filosofia"],
    "Virtude": ["Hábito", "Bem", "Caráter", "Excelência", "Disposição", "Ato", "Moral", "Força", "Qualidade", "Justo"],
    "Justiça": ["Equidade", "Direito", "Dever", "Punição", "Lei", "Moral", "Ordem", "Mérito", "Verdade", "Retidão"],
    "Verdade": ["Realidade", "Fidelidade", "Certeza", "Luz", "Conformidade", "Fato", "Absoluto", "Palavra", "Revelação", "Sinceridade"],
    "Conhecimento": ["Sabedoria", "Ciência", "Razão", "Entendimento", "Estudo", "Verdade", "Fato", "Experiência", "Intuição", "Cognição"],
    "Liberdade": ["Vontade", "Escolha", "Livre-arbítrio", "Ação", "Poder", "Autonomia", "Direito", "Espírito", "Graça", "Responsabilidade"],
    "Criação": ["Início", "Cosmos", "Natureza", "Criador", "Gênesis", "Ordem", "Vida", "Obra", "Mundo", "Beleza"],
    "Eternidade": ["Infinito", "Tempo", "Sempre", "Imutável", "Absoluto", "Deus", "Permanência", "Duração", "Glória", "Perfeição"],
    "Imortalidade": ["Alma", "Vida", "Eterno", "Ressurreição", "Espírito", "Permanência", "Destino", "Futuro", "Glória", "Céu"],
    "Visão": ["Beatitude", "Ver", "Deus", "Glória", "Luz", "Entendimento", "Revelação", "Face", "Imagem", "Presença"],
    "Amor": ["Caridade", "Agape", "Afeto", "Bondade", "Sacrifício", "Doador", "União", "Graça", "Virtude", "Cuidado"],
    "Misericórdia": ["Compaixão", "Piedade", "Perdão", "Graça", "Favor", "Cuidado", "Amor", "Justiça", "Alívio", "Socorro"],
    "Bondade": ["Virtude", "Bem", "Misericórdia", "Caráter", "Amor", "Graça", "Ação", "Doçura", "Qualidade", "Natureza"],
    "Paciência": ["Longanimidade", "Espera", "Suportar", "Virtude", "Tempo", "Paz", "Confiança", "Fé", "Esperança", "Serenidade"],
    "Fidelidade": ["Verdade", "Constância", "Lealdade", "Pacto", "Aliança", "Fé", "Promessa", "Firmeza", "Integridade", "Confiança"],
    "Humildade": ["Modéstia", "Simplicidade", "Pobreza", "Serviço", "Coração", "Reconhecimento", "Virtude", "Graça", "Pequeno", "Submissão"],
    "Mansidão": ["Suavidade", "Paz", "Controle", "Espírito", "Temperança", "Bondade", "Virtude", "Calma", "Moderação", "Doçura"],
    "Temperança": ["Moderação", "Domínio", "Equilíbrio", "Virtude", "Razão", "Controle", "Sobriedade", "Castidade", "Retidão", "Vontade"],
    "Poder": ["Força", "Autoridade", "Onipotência", "Capacidade", "Ato", "Dinamismo", "Domínio", "Energia", "Poderio", "Eficácia"],
    "Autoridade": ["Direito", "Poder", "Lei", "Comando", "Governo", "Ordens", "Submissão", "Ofício", "Responsabilidade", "Verdade"],
    "Ensino": ["Doutrina", "Instrução", "Educação", "Mestre", "Discípulo", "Conhecimento", "Verdade", "Sabedoria", "Mentoria", "Palavra"],
    "Doutrina": ["Ensino", "Dogma", "Teologia", "Verdade", "Catequese", "Instrução", "Preceito", "Fé", "Igreja", "Tradição"],
    "Dogma": ["Definição", "Verdade", "Fé", "Concílio", "Doutrina", "Autoridade", "Fixação", "Ortodoxia", "Certeza", "Símbolo"],
    "Mistério": ["Escondido", "Revelação", "Incompreensível", "Segredo", "Divino", "Fé", "Sacramento", "Oculto", "Profundidade", "Espiritual"],
    "Revelação": ["Manifestação", "Palavra", "Escritura", "Luz", "Verdade", "Desvelamento", "Voz", "Geral", "Especial", "Inspirada"],
    "Inspiração": ["Sopro", "Espírito", "Escritura", "Autoridade", "Inerrância", "Verdade", "Suficiência", "Voz", "Poder", "Divina"],
    "Inerrância": ["Verdade", "Erro", "Escritura", "Infalibilidade", "Confiança", "Autoridade", "Perfeição", "Palavra", "Fato", "Integridade"],
    "Infalibilidade": ["Escritura", "Certeza", "Verdade", "Fidelidade", "Confiança", "Autoridade", "Inerrância", "Deus", "Promessa", "Guia"],
    "Suficiência": ["Escritura", "Tudo", "Necessário", "Salvação", "Vida", "Poder", "Verdade", "Autoridade", "Completo", "Perfeito"],
    "Clareza": ["Perspicuidade", "Entendimento", "Escritura", "Sentido", "Simples", "Luz", "Compreensão", "Verdade", "Interpretação", "Ensino"],
    "Tradição": ["História", "Pais", "Transmissão", "Passado", "Continuidade", "Igreja", "Ensino", "Dogma", "Crença", "Costume"],
    "História": ["Tempo", "Eventos", "Passado", "Providência", "Narração", "Fatos", "Cronologia", "Memória", "Relato", "Desenvolvimento"],
    "Provérbio": ["Aforismo", "Sentença", "Máxima", "Sabedoria", "Dito", "Parábola", "Ensino", "Verdade", "Conselho", "Moral"],
    "Parábola": ["História", "Comparação", "Analogia", "Ensino", "Mistério", "Sentido", "Verdade", "Jesus", "Ilustração", "Imagem"],
    "Milagre": ["Sinal", "Poder", "Sobrenatural", "Ato", "Maravilha", "Prodígio", "Graça", "Intervenção", "Natureza", "Deus"],
    "Profecia": ["Futuro", "Palavra", "Revelação", "Mensageiro", "Visão", "Anúncio", "Julgamento", "Consolo", "Boca de Deus", "Cumprimento"],
    "Símbolo": ["Signo", "Representação", "Imagem", "Mistério", "Sacramento", "Verdade", "Sinal", "Sentido", "Expressão", "Rito"],
    "Tipo": ["Sombra", "Antítipo", "Figura", "Promessa", "Cristo", "Realidade", "Imagem", "Antigo", "Novo", "Cumprimento"],
    "Sombra": ["Tipo", "Figura", "Prefiguração", "Lei", "Antigo", "Promessa", "Reflexo", "Verdade", "Cristo", "Incompleto"],
    "Realidade": ["Verdade", "Substância", "Essência", "Ser", "Fato", "Objetividade", "Existência", "Presença", "Vida", "Mundo"],
    "Idealismo": ["Ideia", "Espírito", "Mente", "Pensamento", "Forma", "Realidade", "Subjetivo", "Platão", "Consciência", "Representação"],
    "Materialismo": ["Matéria", "Corpo", "Físico", "Átomo", "Substância", "Mundo", "Sentidos", "Realismo", "Ciência", "Natureza"],
    "Dualismo": ["Dois", "Corpo", "Alma", "Bem", "Mal", "Matéria", "Espírito", "Conflito", "Oposição", "Distinção"],
    "Monismo": ["Um", "Unidade", "Substância", "Tudo", "Panteísmo", "Identidade", "Único", "Absoluto", "Sistema", "Integração"],
    "Determinismo": ["Necessidade", "Causa", "Efeito", "Destino", "Lei", "Ordem", "Previsibilidade", "Sistema", "Cadeia", "Fim"],
    "Fatalismo": ["Destino", "Fado", "Inévitável", "Sorte", "Fim", "Submissão", "Necessidade", "Crença", "Força", "Estático"],
    "Teleologia": ["Fim", "Finalidade", "Propósito", "Desígnio", "Ordem", "Meta", "Alvo", "Causa", "Intenção", "Sentido"],
    "Ontologia": ["Ser", "Ente", "Existência", "Essência", "Substância", "Categorias", "Realidade", "Fundamento", "Estrutura", "Metafísica"],
    "Axiologia": ["Valores", "Ética", "Estética", "Belo", "Bem", "Qualidade", "Juízo", "Hierarquia", "Preço", "Sentido"],
    "Estética": ["Belo", "Arte", "Beleza", "Forma", "Harmonia", "Sensibilidade", "Gosto", "Expressão", "Estilo", "Sublime"],
    "Niilismo": ["Nada", "Negação", "Vazio", "Destruição", "Sentido", "Valores", "Desespero", "Rejeição", "Existência", "Fim"],
    "Estoicismo": ["Razão", "Virtude", "Indiferença", "Controle", "Natureza", "Paz", "Fortaleza", "Dever", "Vontade", "Destino"],
    "Epicurismo": ["Prazer", "Ataraxia", "Átomo", "Amizade", "Mundo", "Serenidade", "Ausência de Dor", "Sentidos", "Felicidade", "Razão"],
    "Platonismo": ["Ideias", "Formas", "Participação", "Caverna", "Reminiscência", "Bem", "Alma", "Dualismo", "Eterno", "Mundo"],
    "Aristotelismo": ["Ato", "Potência", "Lógica", "Substância", "Categorias", "Virtude", "Teleologia", "Motor", "Matéria", "Forma"],
    "Tomismo": ["Tomás", "Razão", "Fé", "Suma", "Ato", "Ser", "Cinco Vias", "Analogia", "Doutrina", "Verdade"]
}

def analyze_and_update():
    project_root = Path.cwd()
    md_dir = project_root / "output" / "markdown"
    meta_dir = project_root / "output" / "metadata"

    if not md_dir.exists() or not meta_dir.exists():
        print("[!] Erro: Diretórios de markdown ou metadata não encontrados.")
        return

    print(f"[*] Iniciando análise semântica de {len(list(md_dir.glob('*.md')))} arquivos...")

    count_updated = 0

    for md_file in md_dir.glob("*.md"):
        # Localiza o respectivo JSON
        json_file = meta_dir / f"{md_file.stem}.json"
        if not json_file.exists():
            continue

        # Lê o conteúdo do Markdown
        try:
            text = md_file.read_text(encoding='utf-8')
        except Exception as e:
            print(f"    [!] Erro ao ler {md_file.name}: {e}")
            continue

        # Dicionário para contar ocorrências de cada conceito
        concept_scores = collections.defaultdict(int)

        for concept, related_terms in KEYWORDS_BASE.items():
            # Cria a lista de termos para busca (Conceito + 10 Relacionados)
            search_terms = [concept] + related_terms
            
            total_matches = 0
            for term in search_terms:
                # Busca exata ignorando maiúsculas/minúsculas
                matches = re.findall(r'\b' + re.escape(term) + r'\b', text, re.IGNORECASE)
                total_matches += len(matches)
            
            # Se a soma das repetições for >= 5, pontua o conceito
            if total_matches >= 5:
                concept_scores[concept] = total_matches

        # Seleciona as TOP 3 palavras-chave (com base na frequência total)
        # Sorteia primeiro pelo score (frequência) descendentemente
        top_concepts = sorted(concept_scores.items(), key=lambda x: x[1], reverse=True)[:3]
        final_keywords = [item[0] for item in top_concepts]

        # Atualiza o JSON
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            metadata["keywords"] = ", ".join(final_keywords)
            
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=4, ensure_ascii=False)
            
            count_updated += 1
            if count_updated % 50 == 0:
                print(f"[*] {count_updated} metadados indexados...")
                
        except Exception as e:
            print(f"    [!] Erro ao atualizar {json_file.name}: {e}")

    print(f"\n[+] SUCESSO! {count_updated} arquivos foram indexados semanticamente com até 3 palavras-chave cada.")

if __name__ == "__main__":
    analyze_and_update()
