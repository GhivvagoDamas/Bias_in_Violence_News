"""PASSO 5 — Grafo RDF (ABox) com fundamentação de cada tripla.

Converte documentos, afirmações, marcadores e anotações validadas em RDF, usando a
ontologia v0.5. Cada tripla de JULGAMENTO (forma, tipo penal, vínculo, fenômeno, sexo
atribuído, mecanismo, marcador) ganha um nó bias:Fundamentacao com a definição que a
licencia, o trecho de evidência e quem a afirmou.

Não depende do rdflib (escreve Turtle/N-Triples direto).
    resultados/rdf/definicoes.ttl   definições, referências e marcadores (gerado dos CSVs)
    resultados/rdf/abox.ttl         dados do corpus (+ abox.nt, mesmo conteúdo)
"""
import hashlib
import re
from collections import Counter, defaultdict

from comum import (C, I, b, d, p, lit, L, PREFIXOS, RDF_TYPE, ler_csv, multivalor, titulo,
                   valor_e_definicao, escrever_turtle, escrever_ntriples)

A = I(RDF_TYPE)
XSD = PREFIXOS["xsd"]


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_\-]", "_", s)[:80]


# ------------------------------------------------------------------ definições
def triplas_definicoes():
    t = []
    for r in ler_csv(C.REFERENCIAS_CSV):
        ref = b(r["ref_id"])
        t += [(ref, A, b("Referencia")), (ref, A, p("owl:NamedIndividual")),
              (ref, p("dcterms:bibliographicCitation"), lit(r["citacao"])),
              (ref, b("statusVerificacao"), lit(r["status"]))]
        if r["url"]:
            t.append((ref, b("urlFonte"), L(r["url"], XSD + "anyURI")))
    tipo = {"legal": "DefinicaoLegal", "academica": "DefinicaoAcademica", "operacional": "DefinicaoOperacional"}
    for r in ler_csv(C.DEFINICOES_CSV):
        de = b(r["def_id"])
        t += [(de, A, b("Definicao")), (de, A, p("owl:NamedIndividual")),
              (de, b("tipoDefinicao"), b(tipo[r["tipo"]])),
              (de, b("textoDefinicao"), lit(r["texto"])),
              (de, b("statusVerificacao"), lit(r["status"])),
              (de, p("prov:wasDerivedFrom"), b(r["ref_id"])),
              (de, p("rdfs:label"), lit(f"{r['def_id']} ({r['tipo']}{', padrão' if r['padrao'] == 'sim' else ''})", "pt-BR"))]
        for c in multivalor(r["conceitos"]):
            t.append((de, b("defineConceito"), b(c)))
        for col, prop in (("localizador", "localizador"), ("criterio_inclusao", "criterioInclusao"),
                          ("criterio_exclusao", "criterioExclusao")):
            if r.get(col):
                t.append((de, b(prop), lit(r[col])))
    for m in ler_csv(C.MARCADORES_CSV):
        mk, de = b(m["marcador_id"]), b("def_" + m["marcador_id"])
        t += [(mk, A, b("MarcadorLinguistico")), (mk, A, p("owl:NamedIndividual")),
              (mk, p("rdfs:label"), lit(m["rotulo"], "pt-BR")),
              (mk, p("rdfs:comment"), lit("padrão (regex Python): " + m["regex"], "pt-BR")),
              (de, A, b("Definicao")), (de, A, p("owl:NamedIndividual")),
              (de, b("tipoDefinicao"), b("DefinicaoOperacional")),
              (de, b("defineConceito"), mk),
              (de, b("textoDefinicao"), lit(m["definicao"])),
              (de, b("localizador"), lit("ontologia/marcadores.csv")),
              (de, b("statusVerificacao"), lit("verificado")),
              (de, p("prov:wasDerivedFrom"), b("ref_guia"))]
    return t


# ------------------------------------------------------------------ ABox
class Construtor:
    def __init__(self):
        self.t = []
        self.agentes = set()
        self.n_fund = Counter()

    def add(self, s, pr, o):
        self.t.append((s, pr, o))

    def agente(self, nome: str, software=False):
        ag = d("agente_" + slug(nome or "desconhecido"))
        if ag not in self.agentes:
            self.agentes.add(ag)
            self.add(ag, A, p("prov:SoftwareAgent" if software else "prov:Agent"))
            self.add(ag, p("rdfs:label"), lit(nome or "desconhecido"))
        return ag

    def julgamento(self, s, pred_local: str, valor: str, def_id: str, trecho: str = "", agente=None):
        """Tripla direta + nó de fundamentação."""
        o = b(valor)
        pr = b(pred_local)
        self.add(s, pr, o)
        h = hashlib.sha1(f"{s.v}|{pr.v}|{o.v}|{def_id}".encode()).hexdigest()[:12]
        f = d("fund_" + h)
        self.add(f, A, b("Fundamentacao"))
        self.add(f, b("fundamentaSujeito"), s)
        self.add(f, b("fundamentaPredicado"), pr)
        self.add(f, b("fundamentaObjeto"), o)
        self.add(f, b("segundoDefinicao"), b(def_id))
        if trecho:
            self.add(f, b("trechoEvidencia"), lit(trecho))
        if agente:
            self.add(f, p("prov:wasAttributedTo"), agente)
        self.n_fund[pred_local] += 1


def fonte_iri(doc):
    f = doc["fonte"]
    if f == "instagram":
        return d("post_" + slug(doc["doc_id"])), "InstagramPost"
    if f == "youtube":
        return d("video_" + slug(doc["doc_id"])), "YouTubeVideo"
    return d("portal_" + slug(doc["portal"] or "desconhecido")), "NewsPortal"


def construir_abox():
    k = Construtor()
    docs = ler_csv(C.INTERMEDIARIOS / "documentos.csv")
    afirm = ler_csv(C.INTERMEDIARIOS / "afirmacoes.csv")
    mks = ler_csv(C.INTERMEDIARIOS / "marcadores_detectados.csv")
    eventos = ler_csv(C.INTERMEDIARIOS / "eventos_validos.csv")
    interps = ler_csv(C.INTERMEDIARIOS / "interpretacoes_validas.csv")
    pipeline = k.agente("pipeline_p03_marcadores", software=True)

    fontes = {}
    for doc in docs:
        di = d("doc_" + slug(doc["doc_id"]))
        k.add(di, A, b("Document"))
        if doc["titulo"]:
            k.add(di, p("dcterms:title"), lit(doc["titulo"]))
        if doc["url"]:
            k.add(di, p("dcterms:source"), I(doc["url"]))
        if doc["data_publicacao"]:
            k.add(di, p("dcterms:date"), lit(doc["data_publicacao"]))
        fi, classe = fonte_iri(doc)
        if fi not in fontes:
            k.add(fi, A, b(classe))
            k.add(fi, p("rdfs:label"), lit(doc["portal"] or doc["fonte"]))
        fontes[doc["doc_id"]] = fi

    ev_por_doc = defaultdict(list)
    for e in eventos:
        ev_por_doc[e["doc_id"]].append(d("ev_" + slug(e["evento_id"])))

    for a in afirm:
        ai = d("af_" + slug(a["afirmacao_id"]))
        k.add(ai, A, b("TextualAssertion"))
        k.add(ai, b("hasText"), lit(a["texto"]))
        k.add(ai, b("papelNoDocumento"), lit(a["papel"]))
        k.add(ai, b("ordemNoDocumento"), lit(int(a["ordem"])))
        k.add(ai, b("occursInDocument"), d("doc_" + slug(a["doc_id"])))
        k.add(ai, b("hasSource"), fontes[a["doc_id"]])
        for ev in ev_por_doc.get(a["doc_id"], []):
            k.add(ai, b("describesEvent"), ev)

    for m in mks:
        k.julgamento(d("af_" + slug(m["afirmacao_id"])), "temMarcador", m["marcador"],
                     "def_" + m["marcador"], m["trecho"], pipeline)

    for e in eventos:
        ev = d("ev_" + slug(e["evento_id"]))
        ag = k.agente(e.get("anotador") or "anotador")
        trecho = e.get("trecho_evidencia", "")
        k.add(ev, A, b("DescribedEvent"))
        k.add(d("doc_" + slug(e["doc_id"])), b("relataEvento"), ev)
        for papel, pred in (("perp", "hasPerpetrator"), ("vit", "hasVictim")):
            pa = d(f"ev_{slug(e['evento_id'])}_{papel}")
            k.add(pa, A, b("Participante"))
            k.add(ev, b(pred), pa)
            sexo = e.get(f"{papel}_sexo", "")
            if sexo:
                v, dfn = valor_e_definicao(sexo)
                k.julgamento(pa, "hasSexoAtribuido", v, dfn, trecho, ag)
            for base in multivalor(e.get(f"{papel}_base", "")):
                k.add(pa, b("hasBaseSexo"), b(base))
            idade = e.get(f"{papel}_idade", "")
            if idade.isdigit():
                k.add(pa, b("idadeAproximada"), lit(int(idade)))
        for col, pred in (("vinculo", "hasVinculo"), ("formas", "hasForma"),
                          ("tipos_penais", "hasTipoPenal"), ("fenomenos", "hasFenomenoDescrito")):
            for it in multivalor(e.get(col, "")):
                v, dfn = valor_e_definicao(it)
                k.julgamento(ev, pred, v, dfn, trecho, ag)
        if e.get("aplic_lmp"):
            ap = d(f"ev_{slug(e['evento_id'])}_aplic_lmp")
            k.add(ap, A, b("AplicabilidadeLegal"))
            k.add(ev, b("eventoTemAplicabilidade"), ap)
            k.add(ap, b("aplicaMarco"), b("lei_MariaDaPenha"))
            k.add(ap, b("statusAplicabilidade"), lit(e["aplic_lmp"]))
            if e.get("aplic_lmp_fundamento"):
                k.add(ap, b("fundamento"), lit(e["aplic_lmp_fundamento"]))

    for it in interps:
        ii = d("int_" + slug(it["interp_id"]))
        ai = d("af_" + slug(it["afirmacao_id"]))
        ag = k.agente(it.get("anotador") or "anotador")
        v, dfn = valor_e_definicao(it["mecanismo"])
        k.add(ii, A, b("BiasInterpretation"))
        k.add(ii, b("interpretsAssertion"), ai)
        k.add(ii, b("hasStatus"), b(it["status"]))
        k.add(ii, b("annotatedBy"), ag)
        if it.get("confianca"):
            k.add(ii, b("hasConfidence"), L(str(float(it["confianca"])), XSD + "decimal"))
        if it.get("nota"):
            k.add(ii, b("hasNote"), lit(it["nota"]))
        k.julgamento(ii, "identifiesMechanism", v, dfn, it.get("trecho_evidencia", ""), ag)
        if it.get("trecho_evidencia"):
            evd = d("evid_" + slug(it["interp_id"]))
            k.add(evd, A, b("Evidence"))
            k.add(evd, b("hasSpanText"), lit(it["trecho_evidencia"]))
            k.add(evd, b("spanOf"), ai)
            k.add(ii, b("supportedBy"), evd)
    return k


def executar():
    titulo("PASSO 5 — grafo RDF com fundamentação")
    saida = C.RESULTADOS / "rdf"
    tdef = triplas_definicoes()
    escrever_turtle(tdef, saida / "definicoes.ttl", "Gerado por p05_rdf.py a partir de definicoes.csv, "
                    "referencias.csv e marcadores.csv. Não edite à mão: edite os CSVs.")
    escrever_ntriples(tdef, saida / "definicoes.nt")
    k = construir_abox()
    escrever_turtle(k.t, saida / "abox.ttl", "Gerado por p05_rdf.py (ABox do corpus).")
    escrever_ntriples(k.t, saida / "abox.nt")
    print(f"definições/referências/marcadores: {len(tdef)} triplas")
    print(f"ABox: {len(k.t)} triplas; fundamentações por predicado: {dict(k.n_fund)}")
    return k.t, tdef


if __name__ == "__main__":
    executar()
