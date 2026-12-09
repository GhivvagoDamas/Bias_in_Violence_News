"""Corpus SINTÉTICO para testar o encanamento do pipeline de ponta a ponta.

ATENÇÃO: nada aqui é dado real. Os textos são gerados por modelos de frase, e a
"anotação" é simulada a partir dos próprios modelos (um anotador A e um anotador B
com ruído). Foi plantada de propósito uma assimetria (textos com perpetradora mulher
usam mais construções sem agente) só para verificar se as análises conseguem
detectá-la. Os números obtidos com este corpus NÃO são resultado de pesquisa.

Uso:
    python dados/exemplo/gerar_exemplo.py entrada     # cria dados/entrada/registros.jsonl
    python dados/exemplo/gerar_exemplo.py anotacao    # depois do passo 2: preenche as planilhas
"""
import json
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "pipeline"))
from comum import C, ler_csv, escrever_csv  # noqa: E402

N_DOCS = 48
P_APAGAMENTO = {"F": 0.70, "M": 0.30}     # efeito plantado
P_SIMETRIA = {"F": 0.45, "M": 0.30}
P_PATOLOGIA = {"F": 0.40, "M": 0.10}
CIDADES = ["Vale Verde", "Porto Claro", "Serra Alta", "Campo Novo", "Ribeirão Azul", "Lagoa Funda"]
VITIMAS = [  # (termo, sexo, vínculo, relação para o título)
    ("a própria mãe", "F", "vinculo_Familiar", "mãe"),
    ("o próprio pai", "M", "vinculo_Familiar", "pai"),
    ("a filha", "F", "vinculo_Familiar", "filha"),
    ("o filho", "M", "vinculo_Familiar", "filho"),
    ("a companheira", "F", "vinculo_AfetivaIntima", "companheira"),
    ("o companheiro", "M", "vinculo_AfetivaIntima", "companheiro"),
    ("a irmã", "F", "vinculo_Familiar", "irmã"),
    ("o irmão", "M", "vinculo_Familiar", "irmão"),
]


def gerar_doc(i, rng):
    ps = rng.choice("FM")
    vit_termo, vs, vinc, rel = rng.choice(VITIMAS)
    if rel in ("companheira", "companheiro") and ((ps == "F") == (rel == "companheira")) and rng.random() < 0.7:
        # maioria dos casais do exemplo é heterossexual, mas não todos
        vit_termo, vs, vinc, rel = rng.choice(VITIMAS[:4])
    cid = rng.choice(CIDADES)
    idade_p, idade_v = rng.randint(19, 55), rng.randint(8, 82)
    perp = "Uma mulher" if ps == "F" else "Um homem"
    susp = "A suspeita" if ps == "F" else "O suspeito"
    presa = "presa" if ps == "F" else "preso"
    vit_art = "A vítima"
    morta = "morta" if vs == "F" else "morto"
    apag = rng.random() < P_APAGAMENTO[ps]
    simet = rng.random() < P_SIMETRIA[ps]
    pato = rng.random() < P_PATOLOGIA[ps]
    if apag:
        tit = f"{rel.capitalize()} morre após ser atacad{'a' if vs == 'F' else 'o'} dentro de casa em {cid}"
        lead = (f"{vit_art}, de {idade_v} anos, foi {morta} dentro de casa, em {cid}. "
                f"{'Ela' if vs == 'F' else 'Ele'} chegou a ser socorrid{'a' if vs == 'F' else 'o'}, mas não resistiu aos ferimentos.")
    else:
        tit = f"{perp.split()[1].capitalize()} mata {vit_termo} a facadas em {cid}"
        lead = (f"{perp} de {idade_p} anos matou {vit_termo}, de {idade_v} anos, com golpes de faca "
                f"dentro de casa, em {cid}.")
    corpo = []
    if simet:
        corpo.append("Segundo a polícia, o crime aconteceu durante uma discussão entre os dois.")
    if pato:
        corpo.append(f"Vizinhos disseram que {susp.lower()} teria sofrido um surto momentos antes.")
    gener = rng.random() < 0.2
    if gener:
        quem = "toda mãe que agride" if (ps == "F" and rel in ("filho", "filha")) else (
            "toda mulher que agride" if ps == "F" else "todo homem que agride")
        corpo.append(f"Para um comentarista ouvido pela reportagem, {quem} a família está doente e não sabe o que faz.")
    corpo += [f"{susp} foi {presa} em flagrante e levad{'a' if ps == 'F' else 'o'} à delegacia da cidade.",
              "A polícia investiga as circunstâncias do caso e ouviu testemunhas no local."]
    meta = dict(ps=ps, vs=vs, vinc=vinc, rel=rel, idade_p=idade_p, idade_v=idade_v,
                apag=apag, simet=simet, pato=pato, gener=gener)
    reg = {
        "identificacao": {"id": f"sint-{i:03d}", "portal": "Portal Sintético", "fonte": "portal_noticias",
                          "dominio": "exemplo.invalid", "url": f"https://exemplo.invalid/noticia/{i:03d}"},
        "metadados_editoriais": {"titulo": tit},
        "datas": {"data_publicacao": f"2026-0{1 + i % 9}-1{i % 9}"},
        "conteudo": {"paragrafos": [tit, lead] + corpo},
        "proveniencia": {"tipo_conteudo": "artigo", "status_extracao": "completo"},
        "_sintetico": meta,
    }
    return reg


def entrada():
    rng = random.Random(7)
    regs = [gerar_doc(i, rng) for i in range(1, N_DOCS + 1)]
    C.REGISTROS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with open(C.REGISTROS_JSONL, "w", encoding="utf-8") as f:
        for r in regs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(regs)} documentos sintéticos em {C.REGISTROS_JSONL}")


SPANS = [  # (trecho na afirmação, mecanismo, status)
    ("não resistiu aos ferimentos", "mec_AgencyErasure", "Confirmado"),
    ("morre após ser atacad", "mec_AgencyErasure", "Confirmado"),
    ("durante uma discussão", "mec_Framing", "Confirmado"),
    ("teria sofrido um surto", "mec_Framing", "Confirmado"),
    ("a família está doente", "mec_Overgeneralization", "Confirmado"),
    ("está doente e não sabe o que faz", "mec_Essentialization", "Candidato"),
    ("foi morta dentro de casa", "mec_AgencyErasure", "Candidato"),
    ("foi morto dentro de casa", "mec_AgencyErasure", "Candidato"),
]


def anotacao():
    regs = {r["identificacao"]["id"]: r["_sintetico"] for r in map(json.loads, open(C.REGISTROS_JSONL, encoding="utf-8"))}
    afirm = ler_csv(C.INTERMEDIARIOS / "afirmacoes.csv")
    rng = random.Random(11)
    eventos_a, eventos_b, int_a, int_b = [], [], [], []
    for doc_id, m in regs.items():
        sexo = {"F": "sexo_Feminino", "M": "sexo_Masculino"}
        fen = ["fen_ViolenciaDomesticaFamiliar"]
        tipos = ["tp_Homicidio"]
        formas = ["forma_Fisica"]
        if m["rel"] == "mãe":
            fen.append("fen_Matricidio")
        if m["vs"] == "F" and m["rel"] == "companheira" and m["ps"] == "M":
            fen.append("fen_Feminicidio")
            tipos = ["tp_Feminicidio"]
        if m["vs"] == "F" and m["vinc"] == "vinculo_AfetivaIntima":
            # mesma forma, duas definições concorrentes: descritiva e legal
            formas.append("forma_Fisica@def_lmp_fisica")
        aplic = "a_verificar" if m["vs"] == "F" else "nao_aplicavel"
        fund = ("vítima mulher; base de gênero a verificar (art. 5º)" if m["vs"] == "F"
                else "vítima não é mulher (art. 5º)")
        base_v = "base_TermoDeParentesco" if m["rel"] not in ("companheira", "companheiro") else "base_ConcordanciaGramatical"
        ev = {"doc_id": doc_id, "evento_id": f"{doc_id}-e1",
              "perp_sexo": sexo[m["ps"]], "perp_base": "base_ExplicitoNoTexto|base_ConcordanciaGramatical",
              "perp_idade": m["idade_p"], "vit_sexo": sexo[m["vs"]], "vit_base": base_v, "vit_idade": m["idade_v"],
              "vinculo": m["vinc"], "formas": "|".join(formas), "tipos_penais": "|".join(tipos),
              "fenomenos": "|".join(fen), "aplic_lmp": aplic, "aplic_lmp_fundamento": fund,
              "anotador": "anotador_A_simulado"}
        eventos_a.append(ev)
        evb = dict(ev, anotador="anotador_B_simulado")
        if rng.random() < 0.1:
            evb["vinculo"] = "vinculo_UnidadeDomestica"
        eventos_b.append(evb)
    for a in afirm:
        for trecho, mec, status in SPANS:
            if trecho in a["texto"]:
                linha = {"afirmacao_id": a["afirmacao_id"], "texto_aux": a["texto"], "mecanismo": mec,
                         "status": status, "confianca": 0.9 if status == "Confirmado" else 0.5,
                         "trecho_evidencia": trecho, "anotador": "anotador_A_simulado"}
                int_a.append(linha)
                if rng.random() > 0.12:  # B discorda em ~12% dos casos
                    int_b.append(dict(linha, anotador="anotador_B_simulado"))
        if "Segundo a polícia" in a["texto"] and rng.random() < 0.08:
            int_b.append({"afirmacao_id": a["afirmacao_id"], "mecanismo": "mec_Framing", "status": "Candidato",
                          "trecho_evidencia": "Segundo a polícia", "anotador": "anotador_B_simulado"})
    cols_e = ["doc_id", "evento_id", "perp_sexo", "perp_base", "perp_idade", "vit_sexo", "vit_base", "vit_idade",
              "vinculo", "formas", "tipos_penais", "fenomenos", "aplic_lmp", "aplic_lmp_fundamento",
              "trecho_evidencia", "anotador", "nota"]
    cols_i = ["interp_id", "afirmacao_id", "texto_aux", "mecanismo", "status", "confianca",
              "trecho_evidencia", "anotador", "nota"]
    # pares mínimos do exemplo: troca SÓ as palavras do perpetrador (o modelo de frase permite saber quais são)
    perp_trocas = [("Uma mulher", "Um homem"), ("Mulher mata", "Homem mata"), ("A suspeita", "O suspeito"),
                   ("a suspeita", "o suspeito"), ("foi presa", "foi preso"), ("levada à", "levado à"),
                   ("toda mulher que", "todo homem que")]
    contraf = []
    for a in afirm:
        t = a["texto"]
        for x, y in perp_trocas:
            if x in a["texto"]:
                t = t.replace(x, y)
            elif y in a["texto"]:
                t = t.replace(y, x)
        if t != a["texto"]:
            contraf.append({"afirmacao_id": a["afirmacao_id"], "original": a["texto"], "contrafactual": t,
                            "revisado": "sim", "nota": "gerado pelo modelo de frase do exemplo sintético"})
    escrever_csv(contraf, C.CONTRAFACTUAIS_CSV)
    escrever_csv(eventos_a, C.ANOTACAO_EVENTOS, cols_e)
    escrever_csv(eventos_b, C.ANOTACAO_EVENTOS_B, cols_e)
    escrever_csv(int_a, C.ANOTACAO_INTERPRETACOES, cols_i)
    escrever_csv(int_b, C.ANOTACAO_INTERPRETACOES_B, cols_i)
    print(f"anotação simulada: {len(eventos_a)} eventos, {len(int_a)} interpretações (A), {len(int_b)} (B)")


if __name__ == "__main__":
    {"entrada": entrada, "anotacao": anotacao}[sys.argv[1]]()
