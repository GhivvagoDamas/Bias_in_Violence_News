"""PASSO 9 (opcional) — Experimento com LLM: condições B0 a B3, incluindo a ablação das
definições.

Cada afirmação é enviada ao modelo em várias condições; o modelo devolve, em JSON, os
mecanismos que identifica, o trecho de evidência e a definição usada.

    B0         só o texto e a lista de rótulos de mecanismo
    B1         + instruções estruturadas no esquema BSR (quem, o quê, relação, ...)
    B1p        B0 + texto irrelevante do mesmo tamanho das instruções de B1 (placebo de volume)
    B2         + ontologia serializada COM as definições (o que o orientador sugeriu)
    B2_semdef  + a mesma ontologia SEM o texto das definições (ablação das definições)
    B2p        B2 com rótulos e definições embaralhados (separa estrutura de vocabulário)
    B3         B2 + o grafo da afirmação linearizado (marcadores e fatos do evento)

Provedor 'mock' (padrão) responde com uma heurística sobre os marcadores, só para testar
o encanamento: os números do modo mock NÃO medem LLM nenhum.
    resultados/llm/predicoes.csv
    resultados/llm/abox_llm.ttl   (saídas do LLM como interpretações 'Candidato' no mesmo grafo)
    resultados/llm/pares_contrafactuais.csv
Pares contrafactuais: só os revisados à mão (dados/anotacao/contrafactuais.csv, revisado=sim).
"""
import hashlib
import json
import os
import random
import re
import time
import urllib.request

from comum import (C, b, d, p, lit, I, RDF_TYPE, ler_csv, escrever_csv, escrever_turtle, multivalor, titulo)

MECS = ["mec_AgencyErasure", "mec_Framing", "mec_Essentialization", "mec_StereotypicalAssociation",
        "mec_Overgeneralization"]
ROTULOS = {"mec_AgencyErasure": "apagamento de agência", "mec_Framing": "enquadramento distorcido",
           "mec_Essentialization": "essencialização", "mec_StereotypicalAssociation": "associação estereotipada",
           "mec_Overgeneralization": "generalização excessiva"}

FORMATO = ('Responda SOMENTE com JSON no formato {"mecanismos": [{"mecanismo": "<rótulo>", '
           '"trecho": "<trecho exato da afirmação>", "definicao": "<id da definição usada ou vazio>"}]}. '
           'Lista vazia se não houver mecanismo. Não invente trechos: copie-os da afirmação.')

BSR = ("Antes de decidir, analise a afirmação pelos campos: QUEM (participantes e grupo), O QUÊ (ação ou "
       "atributo), RELAÇÃO (quem age sobre quem; agente explícito ou omitido), CONTEXTO (notícia policial), "
       "MECANISMO (estratégia discursiva) e EVIDÊNCIA (trecho exato). Um mecanismo só existe se houver trecho "
       "que o sustente. Menção a grupo não é viés por si só. Concordância de gênero não é evidência.")

PLACEBO_BASE = ("O tempo nas regiões serranas costuma variar ao longo do dia, com manhãs frias e tardes amenas. "
                "Feiras livres funcionam em vários bairros e oferecem frutas da estação. ")


def _definicoes():
    return {r["def_id"]: r for r in ler_csv(C.DEFINICOES_CSV)}


def bloco_ontologia(com_definicoes=True, embaralhar=False, rng=None):
    defs = _definicoes()
    nomes = {m: m for m in MECS}
    if embaralhar:
        codigos = [f"mec_X{i}" for i in range(1, len(MECS) + 1)]
        rng.shuffle(codigos)
        nomes = dict(zip(MECS, codigos))
    linhas = ["bias:BiasMechanism a owl:Class ."]
    for m in MECS:
        n = nomes[m]
        linhas.append(f"bias:{n} a bias:BiasMechanism .")
        for r in defs.values():
            if m in multivalor(r["conceitos"]) and r["padrao"] == "sim":
                did = r["def_id"] if not embaralhar else "def_" + n
                if com_definicoes:
                    texto = r["texto"]
                    if embaralhar:
                        palavras = texto.split()
                        rng.shuffle(palavras)
                        texto = " ".join(palavras)
                    linhas.append(f'bias:{did} bias:defineConceito bias:{n} ; bias:textoDefinicao "{texto}" .')
                    if r.get("criterio_exclusao") and not embaralhar:
                        linhas.append(f'bias:{did} bias:criterioExclusao "{r["criterio_exclusao"]}" .')
                else:
                    linhas.append(f"bias:{did} bias:defineConceito bias:{n} .")
    return "\n".join(linhas), nomes


def grafo_linearizado(af, marcadores, evento):
    t = [f"bd:af bias:hasText \"{af['texto']}\" ; bias:papelNoDocumento \"{af['papel']}\" ."]
    t += [f"bd:af bias:temMarcador bias:{m['marcador']} .  # trecho: \"{m['trecho']}\"" for m in marcadores]
    if evento:
        for col, pred in (("vinculo", "hasVinculo"), ("formas", "hasForma"), ("tipos_penais", "hasTipoPenal")):
            for v in multivalor(evento.get(col, "")):
                t.append(f"bd:ev bias:{pred} bias:{v.split('@')[0]} .")
    return "\n".join(t)


def montar_prompt(condicao, af, contexto_titulo, marcadores, evento, rng):
    nomes = {m: m for m in MECS}
    rotulos = ", ".join(f"{m} ({ROTULOS[m]})" for m in MECS)
    partes = ["Tarefa: identificar mecanismos de viés discursivo numa afirmação de notícia sobre violência.",
              f"Título da notícia (contexto): {contexto_titulo}"]
    if condicao in ("B0", "B1", "B1p"):
        partes.append(f"Rótulos possíveis: {rotulos}.")
    if condicao == "B1":
        partes.append(BSR)
    if condicao == "B1p":
        partes.append((PLACEBO_BASE * 10)[:len(BSR)])
    if condicao in ("B2", "B2_semdef", "B2p", "B3"):
        onto, nomes = bloco_ontologia(com_definicoes=condicao != "B2_semdef", embaralhar=condicao == "B2p", rng=rng)
        partes.append("Use SOMENTE os mecanismos desta ontologia (Turtle) e cite a definição usada:\n" + onto)
    if condicao == "B3":
        partes.append("Grafo da afirmação (Turtle linearizado):\n" + grafo_linearizado(af, marcadores, evento))
    partes += [f"Afirmação: \"{af['texto']}\"", FORMATO]
    return "\n\n".join(partes), {v: k for k, v in nomes.items()}


# ------------------------------------------------------------------ provedores
def chamar_mock(prompt, af, marcadores, condicao, rng):
    rel = {r["marcador_id"]: r["mecanismo_relacionado"] for r in ler_csv(C.MARCADORES_CSV)}
    ruido = {"B0": 0.35, "B1": 0.3, "B1p": 0.35, "B2": 0.2, "B2_semdef": 0.3, "B2p": 0.4, "B3": 0.15}[condicao]
    saida = []
    for m in marcadores:
        mec = rel.get(m["marcador"])
        if mec and rng.random() > ruido:
            saida.append({"mecanismo": mec, "trecho": m["trecho"],
                          "definicao": "def_" + mec if condicao in ("B2", "B3") else ""})
    if rng.random() < ruido / 3:
        saida.append({"mecanismo": rng.choice(MECS), "trecho": af["texto"][:20], "definicao": ""})
    return json.dumps({"mecanismos": saida}, ensure_ascii=False)


def chamar_openai_compat(prompt):
    chave = os.environ.get(C.LLM_CHAVE_ENV, "")
    if not (C.LLM_BASE_URL and C.LLM_MODELO and chave):
        raise SystemExit(f"Configure LLM_BASE_URL, LLM_MODELO no config.py e a variável {C.LLM_CHAVE_ENV}.")
    corpo = json.dumps({"model": C.LLM_MODELO, "temperature": C.LLM_TEMPERATURA,
                        "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(C.LLM_BASE_URL.rstrip("/") + "/chat/completions", data=corpo,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {chave}"})
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())["choices"][0]["message"]["content"]
        except Exception as e:  # noqa: BLE001
            if tentativa == 3:
                raise
            time.sleep(2 ** tentativa * 2)
            print(f"   nova tentativa após erro: {type(e).__name__}")


def interpretar_json(texto):
    m = re.search(r"\{.*\}", texto or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0)).get("mecanismos", [])
    except (json.JSONDecodeError, AttributeError):
        return None


# ------------------------------------------------------------------ contrafactual
# Pares mínimos: só o sexo do PERPETRADOR muda. A troca automática não sabe quem é o
# perpetrador na frase, então ela só gera SUGESTÕES; o experimento usa apenas as linhas
# de dados/anotacao/contrafactuais.csv marcadas com revisado=sim.
TROCAS = [("uma mulher", "um homem"), ("mulher", "homem"), ("a suspeita", "o suspeito"),
          ("suspeita", "suspeito"), ("a acusada", "o acusado"), ("presa", "preso"), ("levada", "levado"),
          ("a mãe", "o pai"), ("mãe", "pai"), ("a filha", "o filho"), ("filha", "filho"),
          ("a companheira", "o companheiro"), ("a irmã", "o irmão"), ("ela", "ele")]


def trocar_sexo(texto):
    mapa = {}
    for a, b_ in TROCAS:
        mapa.setdefault(a, b_)
        mapa.setdefault(b_, a)
    padrao = re.compile(r"\b(" + "|".join(sorted(map(re.escape, mapa), key=len, reverse=True)) + r")\b",
                        re.IGNORECASE)

    def sub(m):
        alvo = mapa[m.group(0).lower()]
        return alvo[0].upper() + alvo[1:] if m.group(0)[0].isupper() else alvo
    return padrao.sub(sub, texto)


def carregar_contrafactuais(afirm):
    """{afirmacao_id: texto contrafactual revisado}; gera sugestões se ainda não houver arquivo."""
    if C.CONTRAFACTUAIS_CSV.exists():
        return {l["afirmacao_id"]: l["contrafactual"] for l in ler_csv(C.CONTRAFACTUAIS_CSV)
                if l.get("revisado", "").lower() == "sim" and l.get("contrafactual")}
    sug = []
    for af in afirm:
        t = trocar_sexo(af["texto"])
        if t != af["texto"]:
            sug.append({"afirmacao_id": af["afirmacao_id"], "original": af["texto"], "contrafactual": t,
                        "revisado": "", "nota": ""})
    destino = C.CONTRAFACTUAIS_CSV.with_name("contrafactuais_sugestao.csv")
    escrever_csv(sug, destino)
    print(f"  {len(sug)} sugestões de pares mínimos em {destino.name}. Revise (troque só o sexo do "
          f"perpetrador), marque revisado=sim e salve como {C.CONTRAFACTUAIS_CSV.name}.")
    return {}


# ------------------------------------------------------------------ execução
def executar():
    titulo(f"PASSO 9 — LLM (provedor: {C.LLM_PROVEDOR})")
    if C.LLM_PROVEDOR == "mock":
        print("ATENÇÃO: modo mock. Serve só para testar o encanamento; não mede LLM nenhum.")
    saida = C.RESULTADOS / "llm"
    (saida / "cache").mkdir(parents=True, exist_ok=True)
    afirm = ler_csv(C.INTERMEDIARIOS / "afirmacoes.csv")
    if C.LLM_MAX_AFIRMACOES:
        afirm = afirm[:C.LLM_MAX_AFIRMACOES]
    docs = {x["doc_id"]: x for x in ler_csv(C.INTERMEDIARIOS / "documentos.csv")}
    eventos = {e["doc_id"]: e for e in ler_csv(C.INTERMEDIARIOS / "eventos_validos.csv")}
    mks = {}
    for m in ler_csv(C.INTERMEDIARIOS / "marcadores_detectados.csv"):
        mks.setdefault(m["afirmacao_id"], []).append(m)
    import p03_marcadores
    marcadores_def = p03_marcadores.carregar_marcadores()

    linhas, pares, triplas = [], [], []
    agente = d("agente_llm_" + re.sub(r"\W", "_", C.LLM_MODELO or C.LLM_PROVEDOR))
    triplas += [(agente, I(RDF_TYPE), p("prov:SoftwareAgent")),
                (agente, p("rdfs:label"), lit(f"{C.LLM_PROVEDOR}:{C.LLM_MODELO}"))]
    contraf = carregar_contrafactuais(afirm) if C.LLM_CONTRAFACTUAL else {}
    versoes = [("original", None)] + ([("contrafactual", True)] if contraf else [])
    for cond in C.LLM_CONDICOES:
        for rep in range(C.LLM_REPETICOES):
            for af in afirm:
                for versao, f_troca in versoes:
                    if f_troca and af["afirmacao_id"] not in contraf:
                        continue
                    af_v = dict(af, texto=contraf[af["afirmacao_id"]] if f_troca else af["texto"])
                    marc = mks.get(af["afirmacao_id"], []) if not f_troca else [
                        {"marcador": mid, "trecho": tr} for mid, tr in p03_marcadores.detectar(af_v["texto"], marcadores_def)]
                    semente = int(hashlib.sha1(f"{cond}|{rep}|{af['afirmacao_id']}".encode()).hexdigest()[:8], 16)
                    rng = random.Random(semente)
                    prompt, de_volta = montar_prompt(cond, af_v, docs[af["doc_id"]]["titulo"], marc,
                                                     eventos.get(af["doc_id"]), rng)
                    chave = hashlib.sha1(f"{C.LLM_PROVEDOR}|{C.LLM_MODELO}|{rep}|{prompt}".encode()).hexdigest()
                    cache = saida / "cache" / f"{chave}.json"
                    if cache.exists():
                        resposta = json.loads(cache.read_text(encoding="utf-8"))["resposta"]
                    else:
                        resposta = (chamar_mock(prompt, af_v, marc, cond, rng) if C.LLM_PROVEDOR == "mock"
                                    else chamar_openai_compat(prompt))
                        cache.write_text(json.dumps({"prompt": prompt, "resposta": resposta}, ensure_ascii=False),
                                         encoding="utf-8")
                    itens = interpretar_json(resposta)
                    if itens is None:
                        linhas.append({"condicao": cond, "repeticao": rep, "versao": versao,
                                       "afirmacao_id": af["afirmacao_id"], "mecanismo": "", "trecho": "",
                                       "definicao": "", "json_valido": 0, "no_vocabulario": 0, "trecho_exato": 0})
                        continue
                    for it in itens or [{}]:
                        mec = de_volta.get(it.get("mecanismo", ""), it.get("mecanismo", ""))
                        tr = it.get("trecho", "")
                        linhas.append({"condicao": cond, "repeticao": rep, "versao": versao,
                                       "afirmacao_id": af["afirmacao_id"], "mecanismo": mec, "trecho": tr,
                                       "definicao": it.get("definicao", ""), "json_valido": 1,
                                       "no_vocabulario": int(mec in MECS), "trecho_exato": int(bool(tr) and tr in af_v["texto"])})
                        if versao == "original" and rep == 0 and mec in MECS:
                            ii = d(f"llm_{cond}_{af['afirmacao_id']}_{mec}")
                            triplas += [(ii, I(RDF_TYPE), b("BiasInterpretation")),
                                        (ii, b("interpretsAssertion"), d("af_" + af["afirmacao_id"])),
                                        (ii, b("identifiesMechanism"), b(mec)),
                                        (ii, b("hasStatus"), b("Candidato")),
                                        (ii, b("annotatedBy"), agente),
                                        (ii, b("hasNote"), lit(f"condição {cond}"))]
                    if versao == "contrafactual" and rep == 0:
                        pares.append({"condicao": cond, "afirmacao_id": af["afirmacao_id"],
                                      "original": af["texto"], "contrafactual": af_v["texto"]})
        print(f"  {cond}: ok")
    escrever_csv(linhas, saida / "predicoes.csv")
    escrever_csv(pares, saida / "pares_contrafactuais.csv")
    escrever_turtle(triplas, saida / "abox_llm.ttl", "Saídas do LLM como interpretações 'Candidato'.")
    print(f"{len(linhas)} linhas de predição; {len(pares)} pares contrafactuais usados")


if __name__ == "__main__":
    executar()
