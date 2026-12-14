"""Camada de Web Semântica do corpus real, em versão que pode ser publicada.

1. Lê o grafo gerado pelo notebook (trabalho/5_rdf/abox.ttl e definicoes.ttl).
2. Gera uma cópia REDIGIDA: o texto das afirmações (bias:hasText), dos trechos
   (bias:hasSpanText, bias:trechoEvidencia) e os títulos (dcterms:title) são
   trocados por "[texto omitido]". Eventos, participantes, fundamentações,
   definições, IRIs e URLs ficam como estão.
3. Roda sobre o grafo redigido o SHACL, o fechamento OWL 2 RL e todas as
   consultas de pipeline_modular/consultas/*.rq, e salva as saídas.

Como a redação só troca textos, os resultados da validação e das consultas são
os mesmos do grafo completo (o script confere isso para o SHACL e a CQ03).

Saída: resultados/corpus_real/web_semantica/
   abox_redigido.ttl, definicoes.ttl, shacl.txt, <consulta>.csv, resumo.json

Uso:  pip install rdflib owlrl pyshacl
      python scripts/web_semantica_corpus_real.py [pasta do 5_rdf]
      (padrão: trabalho/5_rdf)
"""
import sys
from pathlib import Path

from _comum import (BIAS, CONSULTAS, ONTOLOGIA, RAIZ, carregar, consulta, importar,
                    raciocinar, salvar_csv, salvar_json, shacl)

SAIDA = RAIZ / "resultados" / "corpus_real" / "web_semantica"
OMITIDO = "[texto omitido]"


def main():
    importar()
    import rdflib
    from rdflib import RDF, Literal
    B = rdflib.Namespace(BIAS)
    DCT = rdflib.Namespace("http://purl.org/dc/terms/")

    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "trabalho" / "5_rdf"
    abox, defs = pasta / "abox.ttl", pasta / "definicoes.ttl"
    for f in (abox, defs):
        if not f.exists():
            raise SystemExit(f"Não encontrei {f}. Rode o notebook até o passo 5 com MODO_EXEMPLO = False.")

    completo = carregar(abox)
    redigido = rdflib.Graph()
    for p, ns in completo.namespaces():
        redigido.bind(p, ns)
    sensiveis = {B.hasText, B.hasSpanText, B.trechoEvidencia, DCT.title}
    trocados = 0
    portais = set(completo.subjects(RDF.type, B.NewsPortal))
    for s, p, o in completo:
        if p in sensiveis and isinstance(o, Literal):
            o = Literal(OMITIDO, datatype=o.datatype, lang=o.language)
            trocados += 1
        elif s in portais and p == rdflib.RDFS.label and " | " in str(o):
            o = Literal(str(o).rsplit(" | ", 1)[1])   # rótulo do portal às vezes vem com o título da página
            trocados += 1
        redigido.add((s, p, o))
    SAIDA.mkdir(parents=True, exist_ok=True)
    redigido.serialize(str(SAIDA / "abox_redigido.ttl"), format="turtle")
    (SAIDA / "definicoes.ttl").write_text(defs.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"abox: {len(completo)} triplas; {trocados} textos omitidos -> abox_redigido.ttl")

    g = carregar(ONTOLOGIA, defs)
    for t in redigido:
        g.add(t)
    g_completo = carregar(ONTOLOGIA, defs, abox)

    conforma, n_viol, texto = shacl(g)
    (SAIDA / "shacl.txt").write_text(texto, encoding="utf-8")
    conforma_c, _, _ = shacl(g_completo)
    print(f"SHACL: {'conforme' if conforma else f'{n_viol} violações'} "
          f"(grafo completo: {'conforme' if conforma_c else 'não conforme'})")

    gi = raciocinar(g)
    print(f"OWL RL: {len(g)} -> {len(gi)} triplas")
    linhas_por_consulta = {}
    for rq in sorted(CONSULTAS.glob("*.rq")):
        res = gi.query(rq.read_text(encoding="utf-8"))
        if res.type == "CONSTRUCT":
            res.graph.serialize(str(SAIDA / f"{rq.stem}.ttl"), format="turtle")
            linhas_por_consulta[rq.stem] = len(res.graph)
        else:
            linhas = [["" if v is None else str(v) for v in r] for r in res]
            salvar_csv(SAIDA / f"{rq.stem}.csv", [str(v) for v in res.vars], linhas)
            linhas_por_consulta[rq.stem] = len(linhas)
        print(f"  {rq.stem:55s} {linhas_por_consulta[rq.stem]}")

    _, cq03_c = consulta(g_completo, "cq03_triplas_sem_fundamentacao")
    resumo = {
        "triplas_abox": len(completo),
        "nos_fundamentacao": len(set(completo.subjects(RDF.type, B.Fundamentacao))),
        "documentos": len(set(completo.subjects(RDF.type, B.Document))),
        "afirmacoes": len(set(completo.subjects(RDF.type, B.TextualAssertion))),
        "eventos": len(set(completo.subjects(RDF.type, B.DescribedEvent))),
        "textos_omitidos": trocados,
        "shacl_conforme": conforma,
        "shacl_conforme_grafo_completo": conforma_c,
        "triplas_apos_owl_rl": len(gi),
        "linhas_por_consulta": linhas_por_consulta,
        "cq03_grafo_completo": len(cq03_c),
    }
    salvar_json(SAIDA / "resumo.json", resumo)
    print(f"\nsalvo em {SAIDA}")


if __name__ == "__main__":
    main()
