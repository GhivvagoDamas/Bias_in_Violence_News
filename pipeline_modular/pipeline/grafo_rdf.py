"""Leitura do grafo RDF produzido no passo 5 e montagem de tabelas por documento.

As análises de rede (passo 7) e de classificação (passo 8) partem do RDF, não das
planilhas: o grafo é a fonte única. Usa o rdflib se estiver instalado; senão, o
leitor mínimo de comum.py.
"""
from collections import defaultdict

from comum import C, I, B, L, BIAS, RDF_TYPE, ler_rdf, local


def carregar_triplas():
    t = []
    for f in ("definicoes.ttl", "abox.ttl"):
        t += ler_rdf(C.RESULTADOS / "rdf" / f)
    return t


class Indice:
    def __init__(self, triplas):
        self.t = triplas
        self.po = defaultdict(lambda: defaultdict(list))   # s -> p -> [o]
        self.tipo = defaultdict(set)
        for s, p, o in triplas:
            self.po[s][p].append(o)
            if p.v == RDF_TYPE:
                self.tipo[o].add(s)

    def objs(self, s, prop_local):
        return self.po[s].get(I(BIAS + prop_local), [])

    def um(self, s, prop_local):
        v = self.objs(s, prop_local)
        return v[0] if v else None

    def instancias(self, classe_local):
        return self.tipo.get(I(BIAS + classe_local), set())


def tabela_documentos(idx: Indice, status_ouro=None):
    """Uma linha por documento, com atributos descritivos, mecanismos e marcadores."""
    status_ouro = status_ouro or C.STATUS_OURO
    afirm_por_doc = defaultdict(list)
    for af in idx.instancias("TextualAssertion"):
        doc = idx.um(af, "occursInDocument")
        afirm_por_doc[doc].append(af)
    mec_por_af = defaultdict(set)
    for it in idx.instancias("BiasInterpretation"):
        st = idx.um(it, "hasStatus")
        if st is None or local(st.v) not in status_ouro:
            continue
        af = idx.um(it, "interpretsAssertion")
        for m in idx.objs(it, "identifiesMechanism"):
            mec_por_af[af].add(local(m.v))
    linhas = []
    for doc in sorted(idx.instancias("Document"), key=lambda x: x.v):
        evs = idx.objs(doc, "relataEvento")
        if not evs:
            continue
        ev = evs[0]
        perp, vit = idx.um(ev, "hasPerpetrator"), idx.um(ev, "hasVictim")
        sx = lambda pa: local(idx.um(pa, "hasSexoAtribuido").v) if pa and idx.um(pa, "hasSexoAtribuido") else "sexo_Indeterminado"
        afs = sorted(afirm_por_doc[doc], key=lambda a: a.v)
        linha = {
            "doc": doc, "evento": ev, "perp": perp, "vit": vit,
            "perpetrador_sexo": sx(perp), "vitima_sexo": sx(vit),
            "vinculo": sorted(local(o.v) for o in idx.objs(ev, "hasVinculo")),
            "formas": sorted({local(o.v) for o in idx.objs(ev, "hasForma")}),
            "tipos_penais": sorted(local(o.v) for o in idx.objs(ev, "hasTipoPenal")),
            "fenomenos": sorted(local(o.v) for o in idx.objs(ev, "hasFenomenoDescrito")),
            "afirmacoes": afs,
            "mecanismos": sorted({m for a in afs for m in mec_por_af[a]}),
            "marcadores": sorted({local(o.v) for a in afs for o in idx.objs(a, "temMarcador")}),
            "mec_por_af": {a: sorted(mec_por_af[a]) for a in afs},
            "mk_por_af": {a: sorted(local(o.v) for o in idx.objs(a, "temMarcador")) for a in afs},
            "papel_por_af": {a: (idx.um(a, "papelNoDocumento").v if idx.um(a, "papelNoDocumento") else "") for a in afs},
            "texto_por_af": {a: (idx.um(a, "hasText").v if idx.um(a, "hasText") else "") for a in afs},
        }
        linhas.append(linha)
    return linhas


def atributos(linha, incluir=("desc", "marc", "mec"), incluir_perp=False):
    """Conjunto de atributos categóricos do documento (para redes bipartidas)."""
    at = set()
    if "desc" in incluir:
        at |= {f"vinc:{v}" for v in linha["vinculo"]}
        at |= {f"forma:{v}" for v in linha["formas"]}
        at |= {f"tp:{v}" for v in linha["tipos_penais"]}
        at |= {f"fen:{v}" for v in linha["fenomenos"]}
        at.add(f"vit:{linha['vitima_sexo']}")
    if "marc" in incluir:
        at |= {f"mk:{v}" for v in linha["marcadores"]}
    if "mec" in incluir:
        at |= {f"mec:{v}" for v in linha["mecanismos"]}
    if incluir_perp:
        at.add(f"perp:{linha['perpetrador_sexo']}")
    return at
