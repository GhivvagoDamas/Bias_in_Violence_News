"""Controles negativos da camada de Web Semântica (Tabela 3 do artigo).

Injeta, uma de cada vez, cinco falhas conhecidas em cópias do grafo do corpus
sintético e registra quais verificações as detectam:

  SHACL           validação em mundo fechado do grafo assertado (ontologia/shapes.ttl)
  CQ03            triplas de julgamento sem fundamentação (consultas/cq03_*.rq)
  OWL RL + disj.  fechamento OWL 2 RL seguido da checagem de disjunções
                  (consultas/checagem_disjuncoes.rq)

Uma falha conta como detectada por uma verificação quando o resultado muda em
relação ao grafo original (F0): o SHACL deixa de ser conforme ou a consulta
retorna mais linhas que em F0.

Entrada:  resultados/corpus_sintetico/rdf/{definicoes,abox}.ttl + ontologia/
Saída:    resultados/corpus_sintetico/injecao_falhas.json e .csv

Uso:  pip install rdflib owlrl pyshacl
      python scripts/injecao_falhas.py
"""
import time

from _comum import (BIAS, ONTOLOGIA, RAIZ, carregar, consulta, copiar, importar,
                    raciocinar, salvar_csv, salvar_json, shacl)

RDF_SINT = RAIZ / "resultados" / "corpus_sintetico" / "rdf"
SAIDA = RAIZ / "resultados" / "corpus_sintetico"


def main():
    importar()
    import rdflib
    from rdflib import RDF, URIRef
    B = rdflib.Namespace(BIAS)

    base = carregar(ONTOLOGIA, RDF_SINT / "definicoes.ttl", RDF_SINT / "abox.ttl")
    print(f"grafo original: {len(base)} triplas")

    # Fundamentações de hasForma feitas por humanos, ordenadas para a escolha ser determinística.
    funds = sorted(f for f in base.subjects(B.fundamentaPredicado, B.hasForma))
    def chave(f):
        return (base.value(f, B.fundamentaSujeito), base.value(f, B.fundamentaObjeto))
    contagem = {}
    for f in funds:
        contagem[chave(f)] = contagem.get(chave(f), 0) + 1
    unica = next(f for f in funds if contagem[chave(f)] == 1)      # tripla com UMA fundamentação
    alvo_f2 = funds[0]
    eventos = sorted(set(base.subjects(RDF.type, B.DescribedEvent)))
    ev_sem_psico = next(e for e in eventos if (e, B.hasForma, B.forma_Psicologica) not in base)
    ev_f4 = eventos[0]

    def f1(g):
        for d in list(g.objects(unica, B.segundoDefinicao)):
            g.remove((unica, B.segundoDefinicao, d))
        return f"removida a definição de {unica.n3(g.namespace_manager)}"

    def f2(g):
        for d in list(g.objects(alvo_f2, B.segundoDefinicao)):
            g.remove((alvo_f2, B.segundoDefinicao, d))
        g.add((alvo_f2, B.segundoDefinicao, B.def_vinc_familiar))
        return f"{alvo_f2.n3(g.namespace_manager)} passa a usar bias:def_vinc_familiar"

    def f3(g):
        g.add((ev_sem_psico, B.hasForma, B.forma_Psicologica))
        return f"{ev_sem_psico.n3(g.namespace_manager)} hasForma forma_Psicologica, sem fundamentação"

    def f4(g):
        g.add((ev_f4, B.hasPhenomenonType, B.fen_ViolenciaDomesticaFamiliar))
        return f"{ev_f4.n3(g.namespace_manager)} hasPhenomenonType (domínio: BiasInterpretation)"

    def f5(g):
        g.add((B.tp_Homicidio, RDF.type, B.ViolenciaDescrita))
        return "bias:tp_Homicidio declarado também como bias:ViolenciaDescrita (fenômeno)"

    falhas = [
        ("F0", "nenhuma (grafo original)", lambda g: "—"),
        ("F1", "fundamentação sem definição", f1),
        ("F2", "definição de outro conceito", f2),
        ("F3", "tripla sem fundamentação", f3),
        ("F4", "propriedade de interpretação em evento", f4),
        ("F5", "tipo penal declarado como fenômeno", f5),
    ]

    resultados, ref = [], None
    for cod, desc, injetar in falhas:
        t0 = time.time()
        g = copiar(base)
        detalhe = injetar(g)
        conforma, n_viol, _ = shacl(g)
        _, cq03 = consulta(g, "cq03_triplas_sem_fundamentacao")
        _, disj = consulta(raciocinar(g), "checagem_disjuncoes")
        r = {"falha": cod, "descricao": desc, "injecao": detalhe,
             "shacl_conforme": conforma, "shacl_violacoes": n_viol,
             "cq03_linhas": len(cq03), "disjuncoes_linhas": len(disj)}
        if ref is None:
            ref = r
        r["detectada_shacl"] = cod != "F0" and (ref["shacl_conforme"] and not conforma)
        r["detectada_cq03"] = cod != "F0" and len(cq03) > ref["cq03_linhas"]
        r["detectada_owl_rl"] = cod != "F0" and len(disj) > ref["disjuncoes_linhas"]
        resultados.append(r)
        print(f"{cod}  SHACL={'conforme' if conforma else f'{n_viol} violações'}  "
              f"CQ03={len(cq03)}  disjunções={len(disj)}  ({time.time() - t0:.0f}s)")

    salvar_json(SAIDA / "injecao_falhas.json", resultados)
    cab = ["falha", "descricao", "detectada_shacl", "detectada_cq03", "detectada_owl_rl",
           "shacl_violacoes", "cq03_linhas", "disjuncoes_linhas", "injecao"]
    salvar_csv(SAIDA / "injecao_falhas.csv", cab, [[r[c] for c in cab] for r in resultados])
    print(f"\nsalvo em {SAIDA / 'injecao_falhas.json'} e .csv")
    if ref["shacl_conforme"] is False or ref["cq03_linhas"] or ref["disjuncoes_linhas"]:
        print("ATENÇÃO: o grafo original (F0) já não passa em alguma verificação; revise antes de interpretar.")


if __name__ == "__main__":
    main()
