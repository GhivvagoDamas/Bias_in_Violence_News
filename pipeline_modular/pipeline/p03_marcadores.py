"""PASSO 3 — Marcadores linguísticos automáticos.

Aplica os padrões de ontologia/marcadores.csv a cada afirmação. É uma etapa
determinística e reprodutível: o mesmo texto sempre gera os mesmos marcadores.
Marcador é indício, não interpretação: ele NÃO cria mecanismo de viés. Serve para
(a) ajudar a anotação humana e (b) dar às análises de rede e de classificação
atributos que não dependem do julgamento do anotador.
    dados/intermediario/marcadores_detectados.csv
"""
import re

from comum import C, ler_csv, escrever_csv, titulo


def carregar_marcadores():
    ms = ler_csv(C.MARCADORES_CSV)
    for m in ms:
        m["re"] = re.compile(m["regex"], re.IGNORECASE)
    return ms


def detectar(texto: str, marcadores) -> list[tuple[str, str]]:
    achados = []
    for m in marcadores:
        for hit in m["re"].finditer(texto):
            achados.append((m["marcador_id"], hit.group(0)))
    return achados


def executar():
    titulo("PASSO 3 — marcadores linguísticos")
    marcadores = carregar_marcadores()
    afirm = ler_csv(C.INTERMEDIARIOS / "afirmacoes.csv")
    linhas = []
    for a in afirm:
        for mid, trecho in detectar(a["texto"], marcadores):
            linhas.append({"afirmacao_id": a["afirmacao_id"], "doc_id": a["doc_id"],
                           "marcador": mid, "trecho": trecho})
    escrever_csv(linhas, C.INTERMEDIARIOS / "marcadores_detectados.csv",
                 ["afirmacao_id", "doc_id", "marcador", "trecho"])
    cont = {}
    for l in linhas:
        cont[l["marcador"]] = cont.get(l["marcador"], 0) + 1
    print(f"{len(linhas)} ocorrências em {len({l['afirmacao_id'] for l in linhas})} afirmações")
    for k, v in sorted(cont.items(), key=lambda x: -x[1]):
        print(f"  {k:22s} {v}")
    return linhas


if __name__ == "__main__":
    executar()
