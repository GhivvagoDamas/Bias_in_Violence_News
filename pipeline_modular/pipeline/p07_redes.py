"""PASSO 7 — Redes Complexas.

7a. Visão geral do grafo de conhecimento (ABox + definições): tamanho, componentes,
    distribuição de grau e os nós mais centrais — em especial, quais DEFINIÇÕES
    sustentam mais triplas (centralidade das definições).
7b. Rede bipartida documento × atributo (mecanismos, marcadores, atributos descritivos
    e sexo do perpetrador) projetada nos atributos com peso = coocorrência acima do
    esperado ao acaso; comunidades (Louvain) e teste da
    hipótese H3: a modularidade observada é maior que a de um modelo nulo que preserva
    os graus dos dois lados (rewiring bipartido)?
7c. Assimetria por sexo do perpetrador: para cada atributo, P(atributo | perpetradora)
    − P(atributo | perpetrador), com IC 95% por bootstrap, p por permutação e correção
    de Benjamini-Hochberg.
7d. Uso das definições por sexo da vítima (a "lente" legal × descritiva).
Saídas em resultados/redes/.
"""
import random
from collections import Counter, defaultdict

import networkx as nx
import numpy as np

from comum import C, I, L, RDF_TYPE, curto, escrever_csv, local, salvar_json, titulo
from grafo_rdf import Indice, atributos, carregar_triplas, tabela_documentos

# fora da topologia: tipos, rótulos e proveniência (agentes e portal viram hubs artificiais)
IGNORAR_PRED = {RDF_TYPE, "http://www.w3.org/2000/01/rdf-schema#label",
                "http://www.w3.org/2000/01/rdf-schema#comment",
                "http://www.w3.org/ns/prov#wasAttributedTo",
                "https://w3id.org/bias-discourse/0.3/annotatedBy",
                "https://w3id.org/bias-discourse/0.3/hasSource",
                "https://w3id.org/bias-discourse/0.3/fundamentaPredicado"}


# ------------------------------------------------------------------ 7a
def visao_geral(triplas, idx, saida):
    g = nx.Graph()
    for s, p, o in triplas:
        if p.v in IGNORAR_PRED or isinstance(o, L):
            continue
        g.add_edge(curto(s), curto(o), pred=curto(p))
    graus = dict(g.degree())
    comps = sorted((len(c) for c in nx.connected_components(g)), reverse=True)
    resumo = {
        "nos": g.number_of_nodes(), "arestas": g.number_of_edges(),
        "densidade": nx.density(g), "componentes": len(comps), "maior_componente": comps[0] if comps else 0,
        "grau_medio": float(np.mean(list(graus.values()))) if graus else 0,
        "grau_max": max(graus.values()) if graus else 0,
        "clustering_medio": nx.average_clustering(g),
    }
    hubs = sorted(graus.items(), key=lambda x: -x[1])[:20]
    escrever_csv([{"no": n, "grau": k} for n, k in hubs], saida / "kg_hubs.csv")
    # centralidade das definições = quantas fundamentações apontam para cada uma
    uso = Counter()
    for f in idx.instancias("Fundamentacao"):
        for dfn in idx.objs(f, "segundoDefinicao"):
            uso[curto(dfn)] += 1
    tipo = {curto(dfn): local(idx.um(dfn, "tipoDefinicao").v) for dfn in idx.instancias("Definicao")}
    status = {curto(dfn): idx.um(dfn, "statusVerificacao").v for dfn in idx.instancias("Definicao")}
    linhas = [{"definicao": k, "tipo": tipo.get(k, ""), "status": status.get(k, ""), "n_triplas": v}
              for k, v in uso.most_common()]
    escrever_csv(linhas, saida / "definicoes_centralidade.csv")
    hist = Counter(graus.values())
    escrever_csv([{"grau": k, "n_nos": v} for k, v in sorted(hist.items())], saida / "kg_distribuicao_grau.csv")
    salvar_json(resumo, saida / "kg_resumo.json")
    print(f"7a grafo: {resumo['nos']} nós, {resumo['arestas']} arestas, {resumo['componentes']} componente(s); "
          f"definições mais usadas: {[l['definicao'] for l in linhas[:3]]}")
    return g


# ------------------------------------------------------------------ 7b
def projecao(arestas_bip, max_freq=0.9):
    """arestas (doc, atributo) -> grafo de coocorrência EXCEDENTE entre atributos.

    peso(i, j) = coocorrência observada − esperada sob independência (f_i·f_j/N);
    só entram pares que coocorrem mais do que o acaso prevê. Atributos presentes em
    mais de max_freq dos documentos são retirados (quase não informam).
    """
    por_doc = defaultdict(set)
    for d_, a in arestas_bip:
        por_doc[d_].add(a)
    n = len(por_doc)
    freq = Counter(a for ats in por_doc.values() for a in ats)
    manter = {a for a, f in freq.items() if f / n <= max_freq}
    obs = Counter()
    for ats in por_doc.values():
        ats = sorted(ats & manter)
        for i in range(len(ats)):
            for j in range(i + 1, len(ats)):
                obs[(ats[i], ats[j])] += 1
    g = nx.Graph()
    g.add_nodes_from(sorted(manter))
    for (a, b_), c in sorted(obs.items()):
        excesso = c - freq[a] * freq[b_] / n
        if excesso > 0:
            g.add_edge(a, b_, weight=excesso, coocorrencias=c)
    return g


def modularidade_louvain(g, semente):
    if g.number_of_edges() == 0:
        return 0.0, []
    comms = nx.community.louvain_communities(g, weight="weight", seed=semente)
    return nx.community.modularity(g, comms, weight="weight"), comms


def rewiring_bipartido(arestas, rng, trocas_por_aresta=10):
    """Troca de pontas preservando o grau de cada documento e de cada atributo."""
    ar = list(arestas)
    conj = set(ar)
    for _ in range(trocas_por_aresta * len(ar)):
        i, j = rng.randrange(len(ar)), rng.randrange(len(ar))
        (d1, a1), (d2, a2) = ar[i], ar[j]
        if d1 == d2 or a1 == a2 or (d1, a2) in conj or (d2, a1) in conj:
            continue
        conj -= {(d1, a1), (d2, a2)}
        conj |= {(d1, a2), (d2, a1)}
        ar[i], ar[j] = (d1, a2), (d2, a1)
    return ar


def comunidades(docs, saida):
    arestas = [(curto(l["doc"]), a) for l in docs for a in sorted(atributos(l, incluir_perp=True))]
    gp = projecao(arestas)
    q_obs, comms = modularidade_louvain(gp, C.SEMENTE)
    rng = random.Random(C.SEMENTE)
    n_nulo = max(50, C.N_PERMUTACOES // 5)
    nulos = [modularidade_louvain(projecao(rewiring_bipartido(arestas, rng)), C.SEMENTE)[0] for _ in range(n_nulo)]
    z = (q_obs - np.mean(nulos)) / (np.std(nulos) or float("nan"))
    p_val = (1 + sum(q >= q_obs for q in nulos)) / (1 + len(nulos))
    linhas = [{"comunidade": i, "atributo": a, "grau_ponderado": gp.degree(a, weight="weight")}
              for i, c in enumerate(sorted(comms, key=len, reverse=True)) for a in sorted(c)]
    escrever_csv(linhas, saida / "comunidades_atributos.csv")
    res = {"modularidade_observada": q_obs, "modularidade_nula_media": float(np.mean(nulos)),
           "modularidade_nula_dp": float(np.std(nulos)), "z": float(z), "p_valor": p_val,
           "n_modelos_nulos": n_nulo, "n_comunidades": len(comms)}
    salvar_json(res, saida / "comunidades_teste_H3.json")
    print(f"7b comunidades: Q={q_obs:.3f} vs nulo {np.mean(nulos):.3f}±{np.std(nulos):.3f} (z={z:.2f}, p={p_val:.3f}); "
          f"{len(comms)} comunidades")
    _desenhar(gp, comms, saida / "rede_atributos.png")
    return gp, comms, res


def _desenhar(g, comms, caminho):
    try:
        from matplotlib.figure import Figure   # API orientada a objetos: não mexe no backend do notebook
    except ImportError:
        return
    cor = {n: i for i, c in enumerate(sorted(comms, key=len, reverse=True)) for n in c}
    pos = nx.spring_layout(g, weight="weight", seed=C.SEMENTE, k=0.9)
    fig = Figure(figsize=(11, 8))
    ax = fig.subplots()
    wmax = max([d["weight"] for *_, d in g.edges(data=True)] or [1])
    larg = [0.3 + 2.5 * g[u][v]["weight"] / wmax for u, v in g.edges()]
    nx.draw_networkx_edges(g, pos, width=larg, alpha=0.25, ax=ax)
    tam = [80 + 12 * g.degree(n, weight="weight") ** 0.8 for n in g]
    nx.draw_networkx_nodes(g, pos, node_size=tam, node_color=[cor.get(n, 0) for n in g], cmap="tab10", ax=ax)
    nx.draw_networkx_labels(g, pos, font_size=7, ax=ax)
    ax.set_title("Coocorrência excedente de atributos nos documentos (cor = comunidade Louvain)")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)


# ------------------------------------------------------------------ 7c
def bh(pvals):
    """Correção de Benjamini-Hochberg."""
    n = len(pvals)
    ordem = np.argsort(pvals)
    q = np.empty(n)
    acum = 1.0
    for pos, i in enumerate(reversed(ordem)):
        rank = n - pos
        acum = min(acum, pvals[i] * n / rank)
        q[i] = acum
    return q


def assimetria(docs, saida):
    alvo = np.array([l["perpetrador_sexo"] for l in docs])
    if not {"sexo_Feminino", "sexo_Masculino"} <= set(alvo):
        print("7c pulado: é preciso ter perpetradoras e perpetradores no corpus")
        return []
    ats = sorted(set().union(*(atributos(l) for l in docs)))
    X = np.array([[a in atributos(l) for a in ats] for l in docs], dtype=float)
    f, m = alvo == "sexo_Feminino", alvo == "sexo_Masculino"
    rng = np.random.default_rng(C.SEMENTE)
    obs = X[f].mean(0) - X[m].mean(0)
    perm = np.zeros((C.N_PERMUTACOES, len(ats)))
    sub = alvo[f | m]
    Xs = X[f | m]
    for k in range(C.N_PERMUTACOES):
        s = rng.permutation(sub)
        perm[k] = Xs[s == "sexo_Feminino"].mean(0) - Xs[s == "sexo_Masculino"].mean(0)
    p_val = (1 + (np.abs(perm) >= np.abs(obs)).sum(0)) / (1 + C.N_PERMUTACOES)
    boot = np.zeros((C.N_PERMUTACOES, len(ats)))
    iF, iM = np.where(f)[0], np.where(m)[0]
    for k in range(C.N_PERMUTACOES):
        bf, bm = rng.choice(iF, len(iF)), rng.choice(iM, len(iM))
        boot[k] = X[bf].mean(0) - X[bm].mean(0)
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    q = bh(p_val)
    linhas = [{"atributo": a, "p_perpetradora": round(X[f][:, j].mean(), 3), "p_perpetrador": round(X[m][:, j].mean(), 3),
               "diferenca": round(obs[j], 3), "ic95_inf": round(lo[j], 3), "ic95_sup": round(hi[j], 3),
               "p_permutacao": round(p_val[j], 4), "q_bh": round(q[j], 4),
               "n_perpetradora": int(f.sum()), "n_perpetrador": int(m.sum())}
              for j, a in enumerate(ats)]
    linhas.sort(key=lambda r: r["p_permutacao"])
    escrever_csv(linhas, saida / "assimetria_por_sexo_do_perpetrador.csv")
    print("7c assimetria (menores p):")
    for r in linhas[:6]:
        print(f"   {r['atributo']:36s} F={r['p_perpetradora']:.2f} M={r['p_perpetrador']:.2f} "
              f"dif={r['diferenca']:+.2f} [{r['ic95_inf']:+.2f},{r['ic95_sup']:+.2f}] p={r['p_permutacao']:.3f} q={r['q_bh']:.3f}")
    _grafico_assimetria(linhas, saida / "assimetria.png")
    return linhas


def _grafico_assimetria(linhas, caminho):
    try:
        from matplotlib.figure import Figure
    except ImportError:
        return
    ls = sorted([l for l in linhas if l["atributo"].startswith(("mec:", "mk:"))], key=lambda r: r["diferenca"])
    if not ls:
        return
    fig = Figure(figsize=(8, 0.45 * len(ls) + 1.5))
    ax = fig.subplots()
    y = np.arange(len(ls))
    dif = np.array([r["diferenca"] for r in ls])
    err = np.array([[r["diferenca"] - r["ic95_inf"] for r in ls], [r["ic95_sup"] - r["diferenca"] for r in ls]])
    ax.errorbar(dif, y, xerr=err, fmt="o", color="#333", ecolor="#999", capsize=3)
    ax.axvline(0, color="#c33", lw=1)
    ax.set_yticks(y, [r["atributo"] for r in ls], fontsize=8)
    ax.set_xlabel("P(atributo | perpetradora) − P(atributo | perpetrador)  (IC 95% bootstrap)")
    ax.set_title("Assimetria de enquadramento por sexo atribuído ao perpetrador")
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)


# ------------------------------------------------------------------ 7d
def definicoes_por_vitima(docs, idx, saida):
    funds_por_suj = defaultdict(list)
    for f in idx.instancias("Fundamentacao"):
        funds_por_suj[idx.um(f, "fundamentaSujeito")].append(f)
    cont = Counter()
    for l in docs:
        for suj in [l["evento"], l["perp"], l["vit"]]:
            for f in funds_por_suj.get(suj, []):
                for dfn in idx.objs(f, "segundoDefinicao"):
                    cont[(local(dfn.v), l["vitima_sexo"])] += 1
    linhas = [{"definicao": k[0], "vitima_sexo": k[1], "n_triplas": v} for k, v in sorted(cont.items())]
    escrever_csv(linhas, saida / "definicoes_por_sexo_da_vitima.csv")
    print(f"7d uso de definições por sexo da vítima: {len(linhas)} combinações")
    return linhas


def executar():
    titulo("PASSO 7 — redes complexas")
    saida = C.RESULTADOS / "redes"
    saida.mkdir(parents=True, exist_ok=True)
    triplas = carregar_triplas()
    idx = Indice(triplas)
    docs = tabela_documentos(idx)
    print(f"{len(docs)} documentos com evento anotado")
    visao_geral(triplas, idx, saida)
    comunidades(docs, saida)
    assimetria(docs, saida)
    definicoes_por_vitima(docs, idx, saida)


if __name__ == "__main__":
    executar()
