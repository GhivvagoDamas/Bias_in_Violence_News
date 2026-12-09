"""Funções compartilhadas: CSV, IRIs, escrita de RDF sem dependências e um leitor
mínimo de Turtle/N-Triples (usado quando o rdflib não está instalado).

O leitor cobre o subconjunto de Turtle usado neste projeto (prefixos, 'a', literais
com @idioma e ^^tipo, números, booleanos, listas (...) e nós em branco [...]).
Para validação completa use o rdflib (passo 6).
"""
from __future__ import annotations

import csv
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as C  # noqa: E402

BIAS = "https://w3id.org/bias-discourse/0.3/"
BD = BIAS + "dados/"
PREFIXOS = {
    "bias": BIAS,
    "bd": BD,
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "prov": "http://www.w3.org/ns/prov#",
    "dcterms": "http://purl.org/dc/terms/",
}
RDF_TYPE = PREFIXOS["rdf"] + "type"


# ------------------------------------------------------------------ termos RDF
@dataclass(frozen=True)
class I:
    """IRI."""
    v: str


@dataclass(frozen=True)
class L:
    """Literal."""
    v: str
    dt: str | None = None
    lang: str | None = None


@dataclass(frozen=True)
class B:
    """Nó em branco."""
    v: str


def b(local: str) -> I:
    return I(BIAS + local)


def d(local: str) -> I:
    return I(BD + local)


def p(curie: str) -> I:
    pre, loc = curie.split(":", 1)
    return I(PREFIXOS[pre] + loc)


def lit(v, lang=None) -> L:
    if isinstance(v, bool):
        return L("true" if v else "false", PREFIXOS["xsd"] + "boolean")
    if isinstance(v, int):
        return L(str(v), PREFIXOS["xsd"] + "integer")
    if isinstance(v, float):
        return L(repr(v), PREFIXOS["xsd"] + "decimal")
    return L(str(v), None, lang)


def local(iri: str) -> str:
    for sep in ("#", "/"):
        if sep in iri:
            iri = iri.rsplit(sep, 1)[1] or iri
    return iri


def curto(t) -> str:
    """Forma curta legível de um termo (para tabelas e redes)."""
    if isinstance(t, I):
        for pre, base in PREFIXOS.items():
            if t.v.startswith(base) and re.fullmatch(r"[A-Za-z0-9_\-]*", t.v[len(base):]):
                return f"{pre}:{t.v[len(base):]}"
        return t.v
    if isinstance(t, B):
        return "_:" + t.v
    return t.v


# ------------------------------------------------------------------ escrita
def _esc(s: str) -> str:
    return (s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
             .replace("\r", "\\r").replace("\t", "\\t"))


def nt(t) -> str:
    if isinstance(t, I):
        return f"<{t.v}>"
    if isinstance(t, B):
        return f"_:{t.v}"
    s = f'"{_esc(t.v)}"'
    if t.lang:
        return s + "@" + t.lang
    if t.dt:
        return s + f"^^<{t.dt}>"
    return s


def ttl_termo(t) -> str:
    if isinstance(t, I):
        c = curto(t)
        return c if c != t.v else f"<{t.v}>"
    if isinstance(t, L) and t.dt and not t.lang:
        dt = curto(I(t.dt))
        return f'"{_esc(t.v)}"^^{dt}'
    return nt(t)


def escrever_ntriples(triplas, caminho: Path):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        for s, pr, o in triplas:
            f.write(f"{nt(s)} {nt(pr)} {nt(o)} .\n")


def escrever_turtle(triplas, caminho: Path, cabecalho: str = ""):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    por_sujeito: dict = {}
    for s, pr, o in triplas:
        por_sujeito.setdefault(s, {}).setdefault(pr, []).append(o)
    linhas = [f"# {l}" for l in cabecalho.splitlines()] if cabecalho else []
    linhas += [f"@prefix {k}: <{v}> ." for k, v in PREFIXOS.items()] + [""]
    for s, props in por_sujeito.items():
        partes = []
        tipos = props.pop(I(RDF_TYPE), None)
        if tipos:
            partes.append("a " + ", ".join(ttl_termo(o) for o in dict.fromkeys(tipos)))
        for pr, objs in props.items():
            partes.append(f"{ttl_termo(pr)} " + ", ".join(ttl_termo(o) for o in dict.fromkeys(objs)))
        linhas.append(ttl_termo(s) + "\n    " + " ;\n    ".join(partes) + " .\n")
    caminho.write_text("\n".join(linhas), encoding="utf-8")


# ------------------------------------------------------------------ leitura mínima
_TOKEN = re.compile(r'''
    (?P<ws>\s+|\#[^\n]*)
  | (?P<long>"""(?:[^"\\]|\\.|"(?!""))*""")
  | (?P<str>"(?:[^"\\\n]|\\.)*")
  | (?P<iri><[^>\s]*>)
  | (?P<kw>@prefix\b|@base\b|PREFIX\b|BASE\b|a\b(?!:)|true\b(?!:)|false\b(?!:))
  | (?P<lang>@[a-zA-Z]+(?:-[a-zA-Z0-9]+)*)
  | (?P<dt>\^\^)
  | (?P<num>[+-]?(?:\d*\.\d+|\d+)(?:[eE][+-]?\d+)?(?![A-Za-z_:]))
  | (?P<bnode>_:[A-Za-z0-9_\-]+)
  | (?P<pname>(?:[A-Za-z][\w\-]*)?:(?:[\w\-]+(?:\.[\w\-]+)*)?)
  | (?P<punct>[;,.\[\]()])
''', re.X)

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "'": "'"}


def _unesc(s: str) -> str:
    return re.sub(r"\\(u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.)",
                  lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] in "uU" and len(m.group(1)) > 1
                  else _ESCAPES.get(m.group(1), m.group(1)), s)


class ErroTurtle(ValueError):
    pass


def ler_turtle(texto: str):
    """Devolve a lista de triplas (I/L/B). Levanta ErroTurtle com a linha do problema."""
    toks = []
    pos = 0
    while pos < len(texto):
        m = _TOKEN.match(texto, pos)
        if not m:
            linha = texto.count("\n", 0, pos) + 1
            raise ErroTurtle(f"linha {linha}: símbolo inesperado {texto[pos:pos+30]!r}")
        if m.lastgroup != "ws":
            toks.append((m.lastgroup, m.group(), texto.count("\n", 0, pos) + 1))
        pos = m.end()
    pref: dict = {}
    triplas = []
    i = 0
    cont = [0]

    def erro(msg):
        linha = toks[min(i, len(toks) - 1)][2] if toks else 0
        raise ErroTurtle(f"linha {linha}: {msg}")

    def novo_bnode():
        cont[0] += 1
        return B(f"b{cont[0]}")

    def termo():
        nonlocal i
        k, v, _ = toks[i]
        if k == "iri":
            i += 1
            return I(v[1:-1])
        if k == "pname":
            i += 1
            pre, loc = v.split(":", 1)
            if pre not in pref:
                erro(f"prefixo não declarado: {pre}:")
            return I(pref[pre] + loc)
        if k == "bnode":
            i += 1
            return B(v[2:])
        if k == "kw" and v == "a":
            i += 1
            return I(RDF_TYPE)
        if k == "kw" and v in ("true", "false"):
            i += 1
            return L(v, PREFIXOS["xsd"] + "boolean")
        if k == "num":
            i += 1
            dt = "integer" if re.fullmatch(r"[+-]?\d+", v) else ("double" if "e" in v.lower() else "decimal")
            return L(v, PREFIXOS["xsd"] + dt)
        if k in ("str", "long"):
            i += 1
            s = _unesc(v[3:-3] if k == "long" else v[1:-1])
            if i < len(toks) and toks[i][0] == "lang":
                i += 1
                return L(s, None, toks[i - 1][1][1:])
            if i < len(toks) and toks[i][0] == "dt":
                i += 1
                dt = termo()
                return L(s, dt.v)
            return L(s)
        if v == "[":
            i += 1
            node = novo_bnode()
            if toks[i][1] != "]":
                lista_props(node)
            if toks[i][1] != "]":
                erro("esperava ']'")
            i += 1
            return node
        if v == "(":
            i += 1
            itens = []
            while toks[i][1] != ")":
                itens.append(termo())
            i += 1
            if not itens:
                return I(PREFIXOS["rdf"] + "nil")
            cabeca = novo_bnode()
            atual = cabeca
            for j, it in enumerate(itens):
                triplas.append((atual, I(PREFIXOS["rdf"] + "first"), it))
                prox = novo_bnode() if j < len(itens) - 1 else I(PREFIXOS["rdf"] + "nil")
                triplas.append((atual, I(PREFIXOS["rdf"] + "rest"), prox))
                atual = prox
            return cabeca
        erro(f"termo inválido {v!r}")

    def lista_props(suj):
        nonlocal i
        while True:
            pred = termo()
            while True:
                triplas.append((suj, pred, termo()))
                if toks[i][1] == ",":
                    i += 1
                    continue
                break
            if toks[i][1] == ";":
                while i < len(toks) and toks[i][1] == ";":
                    i += 1
                if toks[i][1] in (".", "]"):
                    return
                continue
            return

    while i < len(toks):
        k, v, _ = toks[i]
        if v in ("@prefix", "PREFIX"):
            pre = toks[i + 1][1]
            if not pre.endswith(":"):
                erro("prefixo mal formado")
            pref[pre[:-1]] = toks[i + 2][1][1:-1]
            i += 3
            if v == "@prefix":
                if toks[i][1] != ".":
                    erro("esperava '.' após @prefix")
                i += 1
            continue
        suj = termo()
        if toks[i][1] == "." and isinstance(suj, B):
            i += 1
            continue
        lista_props(suj)
        if i >= len(toks) or toks[i][1] != ".":
            erro("esperava '.' no fim da sentença")
        i += 1
    return triplas


def ler_rdf(caminho: Path):
    texto = Path(caminho).read_text(encoding="utf-8")
    return ler_turtle(texto)


# ------------------------------------------------------------------ CSV / JSON
def ler_csv(caminho: Path) -> list[dict]:
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def escrever_csv(linhas: list[dict], caminho: Path, colunas: list[str] | None = None):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    colunas = colunas or (list(linhas[0].keys()) if linhas else [])
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colunas, extrasaction="ignore")
        w.writeheader()
        w.writerows(linhas)


def ler_jsonl(caminho: Path) -> list[dict]:
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def salvar_json(obj, caminho: Path):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def multivalor(celula: str) -> list[str]:
    """'a|b@def_x' -> ['a', 'b@def_x'] (ignora vazios)."""
    return [x.strip() for x in (celula or "").split("|") if x.strip()]


def valor_e_definicao(item: str) -> tuple[str, str | None]:
    """'forma_Fisica@def_lmp_fisica' -> ('forma_Fisica', 'def_lmp_fisica')."""
    if "@" in item:
        v, dfn = item.split("@", 1)
        return v.strip(), dfn.strip() or None
    return item.strip(), None


def titulo(msg: str):
    print("\n" + "=" * 78 + f"\n{msg}\n" + "=" * 78)
