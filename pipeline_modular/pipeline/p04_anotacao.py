"""PASSO 4 — Validação da anotação e acordo entre anotadores.

Confere as planilhas preenchidas contra o vocabulário controlado da ontologia e contra
as definições: cada valor precisa existir como indivíduo nomeado, e cada valor precisa
ter uma definição (a padrão, ou a indicada com '@', ex. forma_Fisica@def_lmp_fisica).
Se houver planilhas de um segundo anotador, calcula o acordo (kappa de Cohen).
    dados/intermediario/eventos_validos.csv
    dados/intermediario/interpretacoes_validas.csv
    resultados/validacao_anotacao.csv     (problemas encontrados)
    resultados/acordo_anotadores.csv      (se houver anotador B)
"""
from collections import defaultdict

from comum import (C, I, RDF_TYPE, b, ler_csv, ler_rdf, escrever_csv, multivalor, titulo,
                   valor_e_definicao, local)

CAMPOS_EVENTO = {
    # coluna: (classe-mãe dos valores aceitos, multivalorado?)
    "perp_sexo": ("SexoAtribuido", False),
    "vit_sexo": ("SexoAtribuido", False),
    "perp_base": ("BaseDeInferenciaSexo", True),
    "vit_base": ("BaseDeInferenciaSexo", True),
    "vinculo": ("RelacaoDeVinculo", False),
    "formas": ("FormaDeViolencia", True),
    "tipos_penais": ("TipoPenal", True),
    "fenomenos": ("ViolenciaDescrita", True),
}
STATUS = {"Candidato", "Confirmado", "Contestado"}
APLIC = {"", "aplicavel", "a_verificar", "nao_aplicavel"}


class Vocabulario:
    """Indivíduos nomeados por classe (com subclasses) e definições por conceito."""

    def __init__(self):
        tr = ler_rdf(C.ONTOLOGIA)
        sub = defaultdict(set)
        tipos = defaultdict(set)
        for s, p, o in tr:
            if p == I("http://www.w3.org/2000/01/rdf-schema#subClassOf") and isinstance(o, I):
                sub[o.v].add(s.v)
            if p == I(RDF_TYPE) and isinstance(s, I):
                tipos[o.v].add(local(s.v))
        self._sub, self._tipos, self._cache = sub, tipos, {}
        self.defs = {r["def_id"]: r for r in ler_csv(C.DEFINICOES_CSV)}
        self.por_conceito = defaultdict(list)
        for r in self.defs.values():
            for c in multivalor(r["conceitos"]):
                self.por_conceito[c].append(r)

    def membros(self, classe_local: str) -> set[str]:
        if classe_local in self._cache:
            return self._cache[classe_local]
        pilha, classes = [b(classe_local).v], set()
        while pilha:
            c = pilha.pop()
            if c not in classes:
                classes.add(c)
                pilha += list(self._sub.get(c, ()))
        self._cache[classe_local] = set().union(*(self._tipos.get(c, set()) for c in classes))
        return self._cache[classe_local]

    def definicao(self, conceito: str, pedida: str | None) -> tuple[str | None, str | None]:
        """Devolve (def_id, erro)."""
        cands = self.por_conceito.get(conceito, [])
        if pedida:
            if pedida not in self.defs:
                return None, f"definição inexistente: {pedida}"
            if conceito not in multivalor(self.defs[pedida]["conceitos"]):
                return None, f"{pedida} não define {conceito}"
            return pedida, None
        padrao = [r for r in cands if r["padrao"] == "sim"]
        if not padrao:
            return None, f"{conceito} não tem definição padrão em definicoes.csv"
        return padrao[0]["def_id"], None


def validar_eventos(linhas, voc, afirm_por_doc, problemas, arquivo):
    validos = []
    for n, l in enumerate(linhas, start=2):
        if not l.get("perp_sexo") and not l.get("formas"):
            continue  # linha ainda não anotada
        ok = True
        saida = dict(l)
        for col, (classe, multi) in CAMPOS_EVENTO.items():
            itens = multivalor(l.get(col, ""))
            if not multi and len(itens) > 1:
                problemas.append({"arquivo": arquivo, "linha": n, "campo": col, "problema": "aceita um valor só"})
                ok = False
            resolvidos = []
            for it in itens:
                v, dpedida = valor_e_definicao(it)
                if v not in voc.membros(classe):
                    problemas.append({"arquivo": arquivo, "linha": n, "campo": col,
                                      "problema": f"valor fora do vocabulário ({classe}): {v}"})
                    ok = False
                    continue
                if col in ("perp_base", "vit_base"):
                    resolvidos.append(v)
                    continue
                dfn, err = voc.definicao(v, dpedida)
                if err:
                    problemas.append({"arquivo": arquivo, "linha": n, "campo": col, "problema": err})
                    ok = False
                resolvidos.append(f"{v}@{dfn}")
            saida[col] = "|".join(resolvidos)
        if l.get("aplic_lmp", "") not in APLIC:
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "aplic_lmp",
                              "problema": f"use um de {sorted(APLIC - {''})}"})
            ok = False
        tr = l.get("trecho_evidencia", "")
        if tr and not any(tr in a for a in afirm_por_doc.get(l["doc_id"], [])):
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "trecho_evidencia",
                              "problema": "aviso: trecho não aparece literalmente nas afirmações do documento"})
        if ok:
            validos.append(saida)
    return validos


def validar_interpretacoes(linhas, voc, texto_afirm, problemas, arquivo):
    validos, contagem = [], defaultdict(int)
    mecs = voc.membros("BiasMechanism")
    for n, l in enumerate(linhas, start=2):
        if not l.get("mecanismo"):
            continue  # afirmação sem mecanismo identificado (negativo explícito)
        v, dpedida = valor_e_definicao(l["mecanismo"])
        ok = True
        if v not in mecs:
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "mecanismo", "problema": f"fora do vocabulário: {v}"})
            ok = False
        dfn, err = voc.definicao(v, dpedida)
        if err:
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "mecanismo", "problema": err})
            ok = False
        if l.get("status") not in STATUS:
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "status", "problema": f"use um de {sorted(STATUS)}"})
            ok = False
        try:
            conf = float(l.get("confianca") or "nan")
            if not (0 <= conf <= 1):
                raise ValueError
        except ValueError:
            if l.get("confianca"):
                problemas.append({"arquivo": arquivo, "linha": n, "campo": "confianca", "problema": "use número entre 0 e 1"})
                ok = False
        if l["afirmacao_id"] not in texto_afirm:
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "afirmacao_id", "problema": "afirmação inexistente"})
            ok = False
        elif l.get("trecho_evidencia") and l["trecho_evidencia"] not in texto_afirm[l["afirmacao_id"]]:
            problemas.append({"arquivo": arquivo, "linha": n, "campo": "trecho_evidencia",
                              "problema": "o span de evidência precisa ser trecho exato da afirmação"})
            ok = False
        if ok:
            contagem[l["afirmacao_id"]] += 1
            saida = dict(l)
            saida["interp_id"] = l.get("interp_id") or f"{l['afirmacao_id']}-i{contagem[l['afirmacao_id']]}"
            saida["mecanismo"] = f"{v}@{dfn}"
            validos.append(saida)
    return validos


def _kappa(a, b_):
    from sklearn.metrics import cohen_kappa_score
    if len(set(a) | set(b_)) < 2:
        return float("nan")
    return float(cohen_kappa_score(a, b_))


def acordo(ev_a, ev_b, in_a, in_b, afirm_ids, mecs):
    linhas = []
    A = {e["doc_id"]: e for e in ev_a}
    Bv = {e["doc_id"]: e for e in ev_b}
    comuns = sorted(set(A) & set(Bv))
    for col, (_, multi) in CAMPOS_EVENTO.items():
        if not multi:
            xa = [A[d_].get(col, "").split("@")[0] for d_ in comuns]
            xb = [Bv[d_].get(col, "").split("@")[0] for d_ in comuns]
            linhas.append({"nivel": "evento", "campo": col, "rotulo": "*", "n": len(comuns), "kappa": _kappa(xa, xb)})
        else:
            rot = {valor_e_definicao(x)[0] for e in list(A.values()) + list(Bv.values()) for x in multivalor(e.get(col, ""))}
            for r in sorted(rot):
                xa = [int(r in [valor_e_definicao(x)[0] for x in multivalor(A[d_].get(col, ""))]) for d_ in comuns]
                xb = [int(r in [valor_e_definicao(x)[0] for x in multivalor(Bv[d_].get(col, ""))]) for d_ in comuns]
                linhas.append({"nivel": "evento", "campo": col, "rotulo": r, "n": len(comuns), "kappa": _kappa(xa, xb)})
    pa = {(i["afirmacao_id"], valor_e_definicao(i["mecanismo"])[0]) for i in in_a}
    pb = {(i["afirmacao_id"], valor_e_definicao(i["mecanismo"])[0]) for i in in_b}
    for m in sorted(mecs):
        xa = [int((a, m) in pa) for a in afirm_ids]
        xb = [int((a, m) in pb) for a in afirm_ids]
        linhas.append({"nivel": "afirmacao", "campo": "mecanismo", "rotulo": m, "n": len(afirm_ids), "kappa": _kappa(xa, xb)})
    return linhas


def executar(estrito: bool = True):
    titulo("PASSO 4 — validação da anotação")
    voc = Vocabulario()
    afirm = ler_csv(C.INTERMEDIARIOS / "afirmacoes.csv")
    texto_afirm = {a["afirmacao_id"]: a["texto"] for a in afirm}
    por_doc = defaultdict(list)
    for a in afirm:
        por_doc[a["doc_id"]].append(a["texto"])
    problemas = []
    ev = validar_eventos(ler_csv(C.ANOTACAO_EVENTOS), voc, por_doc, problemas, C.ANOTACAO_EVENTOS.name)
    it = validar_interpretacoes(ler_csv(C.ANOTACAO_INTERPRETACOES), voc, texto_afirm, problemas,
                                C.ANOTACAO_INTERPRETACOES.name)
    escrever_csv(problemas, C.RESULTADOS / "validacao_anotacao.csv", ["arquivo", "linha", "campo", "problema"])
    erros = [p_ for p_ in problemas if not p_["problema"].startswith("aviso")]
    print(f"eventos válidos: {len(ev)} | interpretações válidas: {len(it)} | "
          f"problemas: {len(erros)} erros, {len(problemas) - len(erros)} avisos")
    for p_ in problemas[:15]:
        print(f"  {p_['arquivo']}:{p_['linha']} [{p_['campo']}] {p_['problema']}")
    if erros and estrito:
        raise SystemExit("Corrija os erros acima (lista completa em resultados/validacao_anotacao.csv).")
    escrever_csv(ev, C.INTERMEDIARIOS / "eventos_validos.csv")
    escrever_csv(it, C.INTERMEDIARIOS / "interpretacoes_validas.csv")

    if C.ANOTACAO_EVENTOS_B.exists() and C.ANOTACAO_INTERPRETACOES_B.exists():
        pb = []
        ev_b = validar_eventos(ler_csv(C.ANOTACAO_EVENTOS_B), voc, por_doc, pb, C.ANOTACAO_EVENTOS_B.name)
        it_b = validar_interpretacoes(ler_csv(C.ANOTACAO_INTERPRETACOES_B), voc, texto_afirm, pb,
                                      C.ANOTACAO_INTERPRETACOES_B.name)
        # no acordo, conta qualquer status (o que se mede é a identificação, antes da adjudicação)
        linhas = acordo(ev, ev_b, it, it_b, list(texto_afirm), voc.membros("BiasMechanism"))
        escrever_csv(linhas, C.RESULTADOS / "acordo_anotadores.csv")
        print("acordo (kappa de Cohen) salvo em resultados/acordo_anotadores.csv")
    return ev, it


if __name__ == "__main__":
    executar()
