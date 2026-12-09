"""PASSO 2 — Afirmações e planilhas de anotação.

Quebra cada documento em afirmações (TextualAssertion): título, subtítulo, lead e as
primeiras frases do corpo; legenda (Instagram); descrição e transcrição (YouTube).
Gera também as planilhas de anotação, sem sobrescrever planilhas já preenchidas:
    dados/intermediario/afirmacoes.csv
    dados/anotacao/eventos.csv          (1 linha por documento/evento)
    dados/anotacao/interpretacoes.csv   (1 linha por afirmação; acrescente linhas se houver
                                          mais de um mecanismo na mesma afirmação)
"""
import json
import re

from comum import C, ler_csv, escrever_csv, titulo

_FRASE = re.compile(r"(?<=[.!?…])\s+(?=[\"“'(A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9])")

COLUNAS_AFIRMACAO = ["afirmacao_id", "doc_id", "papel", "ordem", "texto"]
COLUNAS_EVENTO = ["doc_id", "evento_id", "titulo_aux",
                  "perp_sexo", "perp_base", "perp_idade", "vit_sexo", "vit_base", "vit_idade",
                  "vinculo", "formas", "tipos_penais", "fenomenos",
                  "aplic_lmp", "aplic_lmp_fundamento", "trecho_evidencia", "anotador", "nota"]
COLUNAS_INTERP = ["interp_id", "afirmacao_id", "texto_aux", "mecanismo", "status", "confianca",
                  "trecho_evidencia", "anotador", "nota"]


def frases(texto: str) -> list[str]:
    return [f.strip() for f in _FRASE.split(texto or "") if len(f.strip()) >= C.MIN_CARACTERES_FRASE]


def afirmacoes_do_documento(doc: dict) -> list[dict]:
    pars = json.loads(doc["paragrafos_json"])
    blocos: list[tuple[str, str]] = []
    if doc["titulo"]:
        blocos.append(("titulo", doc["titulo"]))
    if doc["subtitulo"]:
        blocos.append(("subtitulo", doc["subtitulo"]))
    if doc["fonte"] == "instagram":
        blocos += [("legenda", f) for f in frases(" ".join(pars))]
    elif doc["fonte"] == "youtube":
        blocos += [("descricao", f) for f in frases(" ".join(pars))][:C.MAX_FRASES_CORPO]
    else:
        if pars:
            blocos += [("lead", f) for f in frases(pars[0])]
        resto = [f for p in pars[1:] for f in frases(p)]
        blocos += [("corpo", f) for f in resto[:C.MAX_FRASES_CORPO]]
    if doc.get("transcricao"):
        blocos += [("transcricao", f) for f in frases(doc["transcricao"])]
    saida, vistos = [], set()
    for papel, texto in blocos:
        if texto in vistos:
            continue
        vistos.add(texto)
        saida.append({"afirmacao_id": f"{doc['doc_id']}-a{len(saida) + 1:02d}", "doc_id": doc["doc_id"],
                      "papel": papel, "ordem": len(saida) + 1, "texto": texto})
    return saida


def _sem_sobrescrever(caminho):
    return caminho if not caminho.exists() else caminho.with_name(caminho.stem + "_modelo.csv")


def executar():
    titulo("PASSO 2 — afirmações e planilhas de anotação")
    docs = ler_csv(C.INTERMEDIARIOS / "documentos.csv")
    afirm = [a for doc in docs for a in afirmacoes_do_documento(doc)]
    escrever_csv(afirm, C.INTERMEDIARIOS / "afirmacoes.csv", COLUNAS_AFIRMACAO)

    eventos = [{"doc_id": d["doc_id"], "evento_id": f"{d['doc_id']}-e1", "titulo_aux": d["titulo"]} for d in docs]
    interps = [{"interp_id": "", "afirmacao_id": a["afirmacao_id"], "texto_aux": a["texto"]} for a in afirm]
    c_ev = _sem_sobrescrever(C.ANOTACAO_EVENTOS)
    c_in = _sem_sobrescrever(C.ANOTACAO_INTERPRETACOES)
    escrever_csv(eventos, c_ev, COLUNAS_EVENTO)
    escrever_csv(interps, c_in, COLUNAS_INTERP)
    por_papel = {}
    for a in afirm:
        por_papel[a["papel"]] = por_papel.get(a["papel"], 0) + 1
    print(f"{len(afirm)} afirmações de {len(docs)} documentos; por papel: {por_papel}")
    print(f"planilhas: {c_ev.name}, {c_in.name} (em {c_ev.parent})")
    return afirm


if __name__ == "__main__":
    executar()
