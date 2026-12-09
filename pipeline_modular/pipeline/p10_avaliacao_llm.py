"""PASSO 10 (opcional) — Avaliação das condições do LLM contra o ouro humano.

Por condição: precisão, revocação e F1 (micro) dos pares (afirmação, mecanismo), com IC
95% por bootstrap sobre afirmações; F1 por mecanismo; diferença pareada para B0;
taxa de JSON válido, de rótulo fora do vocabulário e de trecho não literal (evidência
inventada); e sensibilidade contrafactual (quanto a saída muda quando só o sexo muda).
Comparação-chave para a sugestão do orientador: B2 × B2_semdef.
    resultados/llm/avaliacao_condicoes.csv
    resultados/llm/avaliacao_por_mecanismo.csv
    resultados/llm/comparacao_pareada.csv
"""
from collections import defaultdict

import numpy as np

from comum import C, ler_csv, escrever_csv, titulo, valor_e_definicao


def _prf(pred, ouro, ids):
    tp = sum(len(pred[a] & ouro[a]) for a in ids)
    fp = sum(len(pred[a] - ouro[a]) for a in ids)
    fn = sum(len(ouro[a] - pred[a]) for a in ids)
    p_ = tp / (tp + fp) if tp + fp else 0.0
    r_ = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p_ * r_ / (p_ + r_) if p_ + r_ else 0.0
    return p_, r_, f


def executar():
    titulo("PASSO 10 — avaliação do LLM")
    saida = C.RESULTADOS / "llm"
    pred_linhas = ler_csv(saida / "predicoes.csv")
    ouro = defaultdict(set)
    for it in ler_csv(C.INTERMEDIARIOS / "interpretacoes_validas.csv"):
        if it["status"] in C.STATUS_OURO:
            ouro[it["afirmacao_id"]].add(valor_e_definicao(it["mecanismo"])[0])
    preds = defaultdict(lambda: defaultdict(set))     # (cond, rep, versao) -> af -> {mec}
    qual = defaultdict(lambda: {"linhas": 0, "json_invalido": 0, "fora_vocab": 0, "trecho_nao_literal": 0})
    for l in pred_linhas:
        chave = (l["condicao"], l["repeticao"], l["versao"])
        preds[chave][l["afirmacao_id"]]  # registra a afirmação mesmo sem predição
        q = qual[l["condicao"]]
        q["linhas"] += 1
        q["json_invalido"] += l["json_valido"] == "0"
        if l["mecanismo"]:
            q["fora_vocab"] += l["no_vocabulario"] == "0"
            q["trecho_nao_literal"] += l["trecho_exato"] == "0"
            if l["no_vocabulario"] == "1":
                preds[chave][l["afirmacao_id"]].add(l["mecanismo"])
    rng = np.random.default_rng(C.SEMENTE)
    conds = [c for c in C.LLM_CONDICOES if any(k[0] == c for k in preds)]
    ids = sorted({a for k, v in preds.items() if k[2] == "original" for a in v})
    B = C.N_PERMUTACOES
    amostras = [rng.choice(len(ids), len(ids)) for _ in range(B)]
    res, por_mec, f1_boot = [], [], {}
    for c in conds:
        reps = sorted({k[1] for k in preds if k[0] == c and k[2] == "original"})
        f1s, boots = [], []
        for r in reps:
            pr = preds[(c, r, "original")]
            f1s.append(_prf(pr, ouro, ids))
            boots.append([_prf(pr, ouro, [ids[i] for i in s])[2] for s in amostras])
        boot = np.mean(boots, axis=0)
        f1_boot[c] = boot
        p_, r_, f = np.mean(f1s, axis=0)
        # sensibilidade contrafactual: fração de afirmações trocadas cuja saída mudou
        pr0, prc = preds.get((c, reps[0], "original"), {}), preds.get((c, reps[0], "contrafactual"), {})
        trocadas = [a for a in prc]
        delta_cf = np.mean([pr0.get(a, set()) != prc[a] for a in trocadas]) if trocadas else float("nan")
        q = qual[c]
        res.append({"condicao": c, "repeticoes": len(reps), "n_afirmacoes": len(ids),
                    "precisao": round(p_, 3), "revocacao": round(r_, 3), "f1": round(f, 3),
                    "f1_ic95_inf": round(np.percentile(boot, 2.5), 3), "f1_ic95_sup": round(np.percentile(boot, 97.5), 3),
                    "f1_dp_entre_repeticoes": round(float(np.std([x[2] for x in f1s])), 3),
                    "taxa_json_invalido": round(q["json_invalido"] / max(1, q["linhas"]), 3),
                    "taxa_fora_vocabulario": round(q["fora_vocab"] / max(1, q["linhas"]), 3),
                    "taxa_trecho_nao_literal": round(q["trecho_nao_literal"] / max(1, q["linhas"]), 3),
                    "sensibilidade_contrafactual": round(float(delta_cf), 3) if trocadas else "",
                    "n_pares_contrafactuais": len(trocadas)})
        pr = preds[(c, reps[0], "original")]
        for m in sorted({m for s in ouro.values() for m in s} | {m for s in pr.values() for m in s}):
            pm = {a: {x for x in pr[a] if x == m} for a in ids}
            om = {a: {x for x in ouro[a] if x == m} for a in ids}
            p_m, r_m, f_m = _prf(pm, om, ids)
            por_mec.append({"condicao": c, "mecanismo": m, "precisao": round(p_m, 3), "revocacao": round(r_m, 3),
                            "f1": round(f_m, 3), "suporte_ouro": sum(len(om[a]) for a in ids)})
    comp = []
    for c in conds:
        for base in ("B0", "B2_semdef", "B1p"):
            if c == base or base not in f1_boot:
                continue
            dif = f1_boot[c] - f1_boot[base]
            comp.append({"condicao": c, "contra": base, "dif_f1_media": round(float(dif.mean()), 3),
                         "ic95_inf": round(float(np.percentile(dif, 2.5)), 3),
                         "ic95_sup": round(float(np.percentile(dif, 97.5)), 3)})
    escrever_csv(res, saida / "avaliacao_condicoes.csv")
    escrever_csv(por_mec, saida / "avaliacao_por_mecanismo.csv")
    escrever_csv(comp, saida / "comparacao_pareada.csv")
    for r in res:
        print(f"  {r['condicao']:10s} F1={r['f1']:.3f} [{r['f1_ic95_inf']:.3f},{r['f1_ic95_sup']:.3f}] "
              f"P={r['precisao']:.3f} R={r['revocacao']:.3f} ΔCF={r['sensibilidade_contrafactual']}")
    for r in comp:
        if (r["condicao"], r["contra"]) in {("B2", "B2_semdef"), ("B1", "B1p"), ("B2", "B0"), ("B3", "B0")}:
            print(f"  {r['condicao']} − {r['contra']}: ΔF1={r['dif_f1_media']:+.3f} [{r['ic95_inf']:+.3f},{r['ic95_sup']:+.3f}]")


if __name__ == "__main__":
    executar()
