"""Funções comuns aos scripts de reprodução da camada de Web Semântica.

Requer:  pip install rdflib owlrl pyshacl
"""
import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ONTOLOGIA = RAIZ / "ontologia" / "bias_ontology_v0.5.ttl"
SHAPES = RAIZ / "ontologia" / "shapes.ttl"
CONSULTAS = RAIZ / "pipeline_modular" / "consultas"
BIAS = "https://w3id.org/bias-discourse/0.3/"


def importar():
    try:
        import rdflib, owlrl, pyshacl  # noqa: F401
    except ImportError as e:
        raise SystemExit(f"Falta uma dependência ({e.name}). Rode:  pip install rdflib owlrl pyshacl")


def carregar(*arquivos):
    import rdflib
    g = rdflib.Graph()
    for f in arquivos:
        g.parse(str(f), format="turtle")
    return g


def copiar(g):
    import rdflib
    h = rdflib.Graph()
    for t in g:
        h.add(t)
    for p, ns in g.namespaces():
        h.bind(p, ns)
    return h


def shacl(g):
    """Valida o grafo ASSERTADO (mundo fechado). Devolve (conforma, n_violacoes, relatorio)."""
    import rdflib
    from pyshacl import validate
    shapes = rdflib.Graph().parse(str(SHAPES), format="turtle")
    conforma, grafo_rel, texto = validate(g, shacl_graph=shapes, inference="none", advanced=True)
    sh = rdflib.Namespace("http://www.w3.org/ns/shacl#")
    n = len(set(grafo_rel.subjects(rdflib.RDF.type, sh.ValidationResult)))
    return bool(conforma), n, texto


def consulta(g, nome):
    """Roda pipeline_modular/consultas/<nome>.rq e devolve (variáveis, linhas)."""
    res = g.query((CONSULTAS / f"{nome}.rq").read_text(encoding="utf-8"))
    linhas = [["" if v is None else str(v) for v in r] for r in res]
    return [str(v) for v in res.vars], linhas


def raciocinar(g):
    """Fechamento OWL 2 RL (owlrl) sobre uma cópia do grafo."""
    import owlrl
    h = copiar(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(h)
    return h


def salvar_csv(caminho, cab, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(linhas)


def salvar_json(caminho, obj):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
