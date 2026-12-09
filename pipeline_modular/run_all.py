"""Roda o pipeline inteiro, na ordem. Uso:
    python run_all.py                 # passos 1 a 8 (+6 só se rdflib estiver instalado)
    python run_all.py --exemplo       # gera o corpus SINTÉTICO e a anotação simulada antes
    python run_all.py --llm           # inclui os passos 9 e 10 (LLM; por padrão em modo 'mock')
    python run_all.py --desde 5       # recomeça de um passo
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "pipeline"))

import p01_documentos, p02_afirmacoes, p03_marcadores, p04_anotacao, p05_rdf  # noqa: E402
import p06_web_semantica, p07_redes, p08_classificacao_grafos  # noqa: E402

args = sys.argv[1:]
desde = int(args[args.index("--desde") + 1]) if "--desde" in args else 1
exemplo = "--exemplo" in args
gerar = [sys.executable, str(RAIZ / "dados" / "exemplo" / "gerar_exemplo.py")]

if exemplo and desde <= 1:
    subprocess.run(gerar + ["entrada"], check=True)
passos = {
    1: p01_documentos.executar,
    2: p02_afirmacoes.executar,
    3: p03_marcadores.executar,
    4: p04_anotacao.executar,
    5: p05_rdf.executar,
    6: lambda: p06_web_semantica.executar(raciocinio=True),
    7: p07_redes.executar,
    8: p08_classificacao_grafos.executar,
}
if "--llm" in args:
    import p09_llm, p10_avaliacao_llm  # noqa: E402
    passos[9] = p09_llm.executar
    passos[10] = p10_avaliacao_llm.executar
for n in sorted(passos):
    if n < desde:
        continue
    if exemplo and n == 4:
        subprocess.run(gerar + ["anotacao"], check=True)
    passos[n]()
print("\nPronto. Resultados em", RAIZ / "resultados")
