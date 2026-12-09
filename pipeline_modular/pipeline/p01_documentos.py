"""PASSO 1 — Documentos.

Lê a saída do seu notebook de coleta (registros.jsonl, schema v1.1) e/ou um CSV de
textos colados à mão, e gera uma tabela única de documentos:
    dados/intermediario/documentos.csv

A coleta em si continua no pipeline_coleta_multimodal.ipynb: este passo só
consome o que ele produziu, sem refazer requisições.
"""
from comum import C, ler_jsonl, ler_csv, escrever_csv, titulo
import hashlib
import json

COLUNAS = ["doc_id", "fonte", "portal", "url", "tipo_conteudo", "data_publicacao",
           "titulo", "subtitulo", "paragrafos_json", "transcricao", "status_extracao", "origem"]


def _paragrafos_de(reg: dict) -> list[str]:
    cont = reg.get("conteudo", {})
    tit = (reg.get("metadados_editoriais", {}).get("titulo") or "").strip()
    pars = cont.get("paragrafos") or [p for p in (cont.get("conteudo_completo") or "").split("\n")]
    pars = [p.strip() for p in pars if p and p.strip()]
    # o extrator de notícias às vezes repete o título como primeiro parágrafo
    return [p for p in pars if p != tit]


def de_registro(reg: dict) -> dict:
    ide = reg.get("identificacao", {})
    meta = reg.get("metadados_editoriais", {})
    prov = reg.get("proveniencia", {})
    return {
        "doc_id": ide.get("id") or "doc-" + hashlib.sha1(ide.get("url", "").encode()).hexdigest()[:12],
        "fonte": ide.get("fonte", ""),
        "portal": ide.get("portal", ""),
        "url": ide.get("url", ""),
        "tipo_conteudo": prov.get("tipo_conteudo", ""),
        "data_publicacao": reg.get("datas", {}).get("data_publicacao", ""),
        "titulo": meta.get("titulo", ""),
        "subtitulo": meta.get("subtitulo", ""),
        "paragrafos_json": json.dumps(_paragrafos_de(reg), ensure_ascii=False),
        "transcricao": reg.get("conteudo", {}).get("transcricao_midia", ""),
        "status_extracao": prov.get("status_extracao", ""),
        "origem": "registros.jsonl",
    }


def de_manual(lin: dict) -> dict:
    url = lin.get("url", "")
    texto = lin.get("texto", "")
    return {
        "doc_id": lin.get("doc_id") or "man-" + hashlib.sha1((url + texto).encode()).hexdigest()[:12],
        "fonte": lin.get("fonte", "manual"),
        "portal": lin.get("portal", ""),
        "url": url,
        "tipo_conteudo": lin.get("tipo_conteudo", ""),
        "data_publicacao": lin.get("data_publicacao", ""),
        "titulo": lin.get("titulo", ""),
        "subtitulo": lin.get("subtitulo", ""),
        "paragrafos_json": json.dumps([p.strip() for p in texto.split("\n") if p.strip()], ensure_ascii=False),
        "transcricao": lin.get("transcricao", ""),
        "status_extracao": "manual",
        "origem": "entrada_manual.csv",
    }


def sobre_violencia(doc: dict) -> bool:
    txt = (doc["titulo"] + " " + doc["subtitulo"] + " " + " ".join(json.loads(doc["paragrafos_json"]))
           + " " + doc["transcricao"]).lower()
    return any(t in txt for t in C.TERMOS_TEMA)


def executar():
    titulo("PASSO 1 — documentos")
    docs = []
    if C.REGISTROS_JSONL.exists():
        regs = ler_jsonl(C.REGISTROS_JSONL)
        docs += [de_registro(r) for r in regs]
        print(f"registros.jsonl: {len(regs)} registros")
    if C.ENTRADA_MANUAL_CSV.exists():
        man = ler_csv(C.ENTRADA_MANUAL_CSV)
        docs += [de_manual(l) for l in man]
        print(f"entrada_manual.csv: {len(man)} linhas")
    if not docs:
        raise SystemExit("Nenhuma entrada. Copie outputs/registros.jsonl do notebook de coleta para "
                         f"{C.REGISTROS_JSONL} ou preencha {C.ENTRADA_MANUAL_CSV}.")
    vistos, unicos = set(), []
    for doc in docs:
        if doc["doc_id"] in vistos:
            continue
        vistos.add(doc["doc_id"])
        unicos.append(doc)
    fora = [x for x in unicos if C.FILTRAR_POR_TEMA and not sobre_violencia(x)]
    manter = [x for x in unicos if x not in fora]
    escrever_csv(manter, C.INTERMEDIARIOS / "documentos.csv", COLUNAS)
    if fora:
        escrever_csv(fora, C.INTERMEDIARIOS / "documentos_fora_do_tema.csv", COLUNAS)
    print(f"documentos: {len(manter)} mantidos, {len(fora)} fora do tema, "
          f"{len(docs) - len(unicos)} duplicados")
    return manter


if __name__ == "__main__":
    executar()
