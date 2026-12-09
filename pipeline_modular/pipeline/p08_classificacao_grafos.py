"""PASSO 8 — Classificação de grafos.

Cada documento vira um grafo pequeno (documento, afirmações, evento, participantes e
os nós do vocabulário ligados a eles). A pergunta é:

    Dá para prever o sexo atribuído ao PERPETRADOR a partir de COMO o texto enquadra o
    caso, sem ver o sexo do perpetrador?

Se o enquadramento (marcadores, mecanismos) prevê o sexo do perpetrador acima do acaso
E acima do que a estrutura do evento já prevê (vínculo, forma, tipo penal, vítima),
há um sinal de assimetria de enquadramento. O nó de sexo do perpetrador é sempre
removido, e o texto nunca entra nos grafos (a concordância de gênero do português
vazaria o rótulo).

Conjuntos de atributos (ablação):
    G_desc   só a estrutura do evento                       (controle)
    G_marc   afirmações + marcadores automáticos             (não depende do anotador)
    G_mec    afirmações + mecanismos confirmados             (depende do anotador)
    G_desc+marc, G_todos
Representação: histograma de rótulos Weisfeiler-Lehman (subárvores até ITERACOES_WL)
+ regressão logística; validação cruzada estratificada e teste de permutação.
Saídas em resultados/classificacao/.
"""
from collections import Counter

import networkx as nx
import numpy as np

from comum import C, curto, escrever_csv, local, salvar_json, titulo
from grafo_rdf import Indice, carregar_triplas, tabela_documentos

CONJUNTOS = {
    "G_desc": {"desc"},
    "G_marc": {"marc"},
    "G_mec": {"mec"},
    "G_desc+marc": {"desc", "marc"},
    "G_todos": {"desc", "marc", "mec"},
}


def grafo_documento(l, partes):
    g = nx.Graph()
    doc = "DOC"
    g.add_node(doc, rotulo="Document")
    ev = "EV"
    g.add_node(ev, rotulo="DescribedEvent")
    g.add_edge(doc, ev, rotulo="relataEvento")
    g.add_node("PERP", rotulo="Participante")   # sem o sexo (é o alvo)
    g.add_node("VIT", rotulo="Participante")
    g.add_edge(ev, "PERP", rotulo="hasPerpetrator")
    g.add_edge(ev, "VIT", rotulo="hasVictim")
    if "desc" in partes:
        for pred, valores in (("hasVinculo", l["vinculo"]), ("hasForma", l["formas"]),
                              ("hasTipoPenal", l["tipos_penais"]), ("hasFenomenoDescrito", l["fenomenos"])):
            for v in valores:
                g.add_node(v, rotulo=v)
                g.add_edge(ev, v, rotulo=pred)
        g.add_node(l["vitima_sexo"], rotulo=l["vitima_sexo"])
        g.add_edge("VIT", l["vitima_sexo"], rotulo="hasSexoAtribuido")
    if partes & {"marc", "mec"}:
        for i, af in enumerate(l["afirmacoes"]):
            n = f"AF{i}"
            g.add_node(n, rotulo="TextualAssertion:" + l["papel_por_af"][af])
            g.add_edge(n, doc, rotulo="occursInDocument")
            if "marc" in partes:
                for mk in l["mk_por_af"][af]:
                    g.add_node(mk, rotulo=mk)
                    g.add_edge(n, mk, rotulo="temMarcador")
            if "mec" in partes:
                for m in l["mec_por_af"][af]:
                    g.add_node(m, rotulo=m)
                    g.add_edge(n, m, rotulo="identifiesMechanism")
    return g


def wl_bag(g, h):
    """Bolsa de rótulos WL: rótulos iniciais + hash de cada subárvore até a iteração h."""
    bag = Counter(f"L0:{d['rotulo']}" for _, d in g.nodes(data=True))
    hs = nx.weisfeiler_lehman_subgraph_hashes(g, node_attr="rotulo", edge_attr="rotulo", iterations=h)
    exemplos = {}
    for n, lista in hs.items():
        for it, hsh in enumerate(lista, start=1):
            chave = f"L{it}:{hsh}"
            bag[chave] += 1
            exemplos.setdefault(chave, f"subárvore de profundidade {it} centrada em {g.nodes[n]['rotulo']}"
                                + " (vizinhos: " + ", ".join(sorted({g.nodes[v]['rotulo'] for v in g[n]}))[:120] + ")")
    return bag, exemplos


def avaliar(bags, y, nome, n_perm):
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict, permutation_test_score
    from sklearn.metrics import balanced_accuracy_score, roc_auc_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import FunctionTransformer

    k = min(C.FOLDS, min(Counter(y).values()))
    if k < 2:
        return None
    cv = StratifiedKFold(n_splits=k, shuffle=True, random_state=C.SEMENTE)
    modelo = make_pipeline(DictVectorizer(sparse=False), FunctionTransformer(np.log1p),
                           LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced"))
    prob = cross_val_predict(modelo, bags, y, cv=cv, method="predict_proba")[:, 1]
    pred = (prob >= 0.5).astype(int)
    _, _, p_val = permutation_test_score(modelo, bags, y, cv=cv, n_permutations=n_perm,
                                         scoring="balanced_accuracy", random_state=C.SEMENTE)
    modelo.fit(bags, y)
    return {"conjunto": nome, "n": len(y), "folds": k,
            "acuracia_balanceada": round(balanced_accuracy_score(y, pred), 3),
            "auc": round(roc_auc_score(y, prob), 3) if len(set(y)) == 2 else float("nan"),
            "p_permutacao": round(p_val, 4)}, modelo


def executar():
    titulo("PASSO 8 — classificação de grafos")
    saida = C.RESULTADOS / "classificacao"
    saida.mkdir(parents=True, exist_ok=True)
    docs = tabela_documentos(Indice(carregar_triplas()))
    if C.ALVO_CLASSIFICACAO == "perpetrador_sexo":
        docs = [l for l in docs if l["perpetrador_sexo"] in ("sexo_Feminino", "sexo_Masculino")]
        y = np.array([int(l["perpetrador_sexo"] == "sexo_Feminino") for l in docs])
        descricao_alvo = "1 = perpetradora (sexo atribuído feminino), 0 = perpetrador"
    else:  # ex.: "mec_AgencyErasure": o documento tem o mecanismo confirmado?
        y = np.array([int(C.ALVO_CLASSIFICACAO in l["mecanismos"]) for l in docs])
        descricao_alvo = f"1 = documento com {C.ALVO_CLASSIFICACAO} confirmado"
        CONJUNTOS.pop("G_mec", None)
        CONJUNTOS.pop("G_todos", None)
    print(f"{len(docs)} grafos; alvo: {descricao_alvo}; positivos: {int(y.sum())}")
    if len(set(y)) < 2:
        print("Só uma classe presente; classificação pulada.")
        return []
    n_perm = max(100, C.N_PERMUTACOES // 5)
    resultados, explicacoes = [], []
    for nome, partes in CONJUNTOS.items():
        bags, exemplos = [], {}
        for l in docs:
            bag, ex = wl_bag(grafo_documento(l, partes), C.ITERACOES_WL)
            bags.append(dict(bag))
            exemplos.update(ex)
        r = avaliar(bags, y, nome, n_perm)
        if r is None:
            continue
        res, modelo = r
        resultados.append(res)
        vec, lr = modelo.steps[0][1], modelo.steps[-1][1]
        coef = lr.coef_[0]
        for j in np.argsort(-np.abs(coef))[:8]:
            f = vec.feature_names_[j]
            explicacoes.append({"conjunto": nome, "atributo_wl": f, "peso": round(float(coef[j]), 3),
                                "lado": "perpetradora" if coef[j] > 0 else "perpetrador",
                                "leitura": f[3:] if f.startswith("L0:") else exemplos.get(f, "")})
        print(f"  {nome:12s} acurácia balanceada={res['acuracia_balanceada']:.3f} AUC={res['auc']:.3f} "
              f"p(permutação)={res['p_permutacao']:.3f}")
    escrever_csv(resultados, saida / "desempenho_por_conjunto.csv")
    escrever_csv(explicacoes, saida / "atributos_mais_informativos.csv")
    salvar_json({"alvo": descricao_alvo, "iteracoes_wl": C.ITERACOES_WL, "permutacoes": n_perm}, saida / "config.json")
    print("Leitura: compare G_marc e G_desc+marc com G_desc. Ganho só em G_mec pode refletir o julgamento "
          "do anotador (que conhecia o sexo), não o texto.")
    return resultados


if __name__ == "__main__":
    executar()
