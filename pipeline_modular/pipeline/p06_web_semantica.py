"""PASSO 6 — Web Semântica: carregar, raciocinar, validar (SHACL) e consultar (SPARQL).

Precisa de:  pip install rdflib owlrl pyshacl     (owlrl e pyshacl são opcionais)
    resultados/consultas/<cq>.csv        resultado de cada consulta de consultas/*.rq
    resultados/consultas/shacl.txt       relatório SHACL
    resultados/rdf/grafo_inferido.ttl    grafo após o raciocínio OWL RL (se --raciocinio)

Uso:  python p06_web_semantica.py [--raciocinio]
A consistência completa (classes insatisfatíveis etc.) deve ser conferida também no
Protégé com HermiT, abrindo bias_ontology_v0.5.ttl + resultados/rdf/*.ttl.
"""
import csv
import sys

from comum import C, titulo


def _carregar():
    import rdflib
    g = rdflib.Graph()
    for f in (C.ONTOLOGIA, C.RESULTADOS / "rdf" / "definicoes.ttl", C.RESULTADOS / "rdf" / "abox.ttl"):
        g.parse(f, format="turtle")
        print(f"  carregado {f.name}: total {len(g)} triplas")
    return g


def _raciocinar(g):
    try:
        import owlrl
    except ImportError:
        print("  owlrl não instalado: consultas que dependem de inferência (CQ06) ficam vazias.")
        return g
    import rdflib
    gi = rdflib.Graph()
    for t in g:
        gi.add(t)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(gi)
    print(f"  OWL RL: {len(g)} -> {len(gi)} triplas")
    gi.serialize(C.RESULTADOS / "rdf" / "grafo_inferido.ttl", format="turtle")
    return gi


def _shacl(g, saida):
    try:
        from pyshacl import validate
    except ImportError:
        print("  pyshacl não instalado: validação SHACL pulada.")
        return
    import rdflib
    shapes = rdflib.Graph().parse(C.SHAPES, format="turtle")
    conforma, _, texto = validate(g, shacl_graph=shapes, inference="none", advanced=True)
    (saida / "shacl.txt").write_text(texto, encoding="utf-8")
    print(f"  SHACL: {'conforme' if conforma else 'NÃO conforme (ver shacl.txt)'}")


def _consultar(g, saida):
    for rq in sorted(C.CONSULTAS.glob("*.rq")):
        q = rq.read_text(encoding="utf-8")
        res = g.query(q)
        nome = saida / (rq.stem + (".ttl" if res.type == "CONSTRUCT" else ".csv"))
        if res.type == "CONSTRUCT":
            res.graph.serialize(nome, format="turtle")
            print(f"  {rq.stem:55s} {len(res.graph)} triplas construídas")
            continue
        linhas = [[("" if v is None else str(v)) for v in r] for r in res]
        with open(nome, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow([str(v) for v in res.vars])
            w.writerows(linhas)
        print(f"  {rq.stem:55s} {len(linhas)} linhas")


def executar(raciocinio: bool = False):
    titulo("PASSO 6 — Web Semântica (rdflib)")
    try:
        import rdflib  # noqa: F401
    except ImportError:
        print("rdflib não instalado. Rode:  pip install rdflib owlrl pyshacl\n"
              "e execute este passo de novo. Os passos 7 e 8 funcionam sem ele.")
        return False
    saida = C.RESULTADOS / "consultas"
    saida.mkdir(parents=True, exist_ok=True)
    g = _carregar()
    _shacl(g, saida)            # valida o que foi ASSERTADO (mundo fechado)
    if raciocinio:
        g = _raciocinar(g)      # depois infere (mundo aberto) e consulta
    _consultar(g, saida)
    return True


if __name__ == "__main__":
    executar(raciocinio="--raciocinio" in sys.argv)
