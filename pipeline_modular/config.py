"""Painel de configuração do experimento. Edite só este arquivo.

Todos os caminhos são relativos à pasta do projeto.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

# ---------------------------------------------------------------- entrada (passo 1)
# Saída do notebook de coleta (pipeline_coleta_multimodal.ipynb): outputs/registros.jsonl
REGISTROS_JSONL = RAIZ / "dados" / "entrada" / "registros.jsonl"
# Textos colados à mão (ex.: legendas do Instagram copiadas sob os termos da plataforma).
# Colunas: doc_id (opcional), url, fonte, portal, titulo, texto
ENTRADA_MANUAL_CSV = RAIZ / "dados" / "entrada" / "entrada_manual.csv"
# Mantém só documentos que mencionam violência (lista abaixo). False = mantém tudo.
FILTRAR_POR_TEMA = True
TERMOS_TEMA = [
    "matou", "matar", "morta", "morto", "esfaque", "agred", "agress", "violência", "homicídio",
    "feminicídio", "assassin", "espanc", "maus-tratos", "lesão corporal", "facada",
]

# ---------------------------------------------------------------- afirmações (passo 2)
MAX_FRASES_CORPO = 6          # quantas frases do corpo entram além de título/subtítulo/lead
MIN_CARACTERES_FRASE = 25

# ---------------------------------------------------------------- anotação (passos 2 e 4)
ANOTACAO_EVENTOS = RAIZ / "dados" / "anotacao" / "eventos.csv"
ANOTACAO_INTERPRETACOES = RAIZ / "dados" / "anotacao" / "interpretacoes.csv"
# Se houver segundo anotador, coloque os arquivos dele aqui (mesmas colunas) para o acordo.
ANOTACAO_EVENTOS_B = RAIZ / "dados" / "anotacao" / "eventos_anotador_B.csv"
ANOTACAO_INTERPRETACOES_B = RAIZ / "dados" / "anotacao" / "interpretacoes_anotador_B.csv"
# Quais status de interpretação entram no "ouro" usado nas análises.
STATUS_OURO = {"Confirmado"}

# ---------------------------------------------------------------- ontologia
# A ontologia e suas tabelas ficam na raiz do repositório (../ontologia).
ONTOLOGIA = RAIZ.parent / "ontologia" / "bias_ontology_v0.5.ttl"
DEFINICOES_CSV = RAIZ.parent / "ontologia" / "definicoes.csv"
REFERENCIAS_CSV = RAIZ.parent / "ontologia" / "referencias.csv"
MARCADORES_CSV = RAIZ.parent / "ontologia" / "marcadores.csv"
SHAPES = RAIZ.parent / "ontologia" / "shapes.ttl"
CONSULTAS = RAIZ / "consultas"

# ---------------------------------------------------------------- saídas
INTERMEDIARIOS = RAIZ / "dados" / "intermediario"
RESULTADOS = RAIZ / "resultados"

# ---------------------------------------------------------------- redes e classificação (passos 7 e 8)
SEMENTE = 42
N_PERMUTACOES = 1000          # testes de permutação / modelo nulo
ALVO_CLASSIFICACAO = "perpetrador_sexo"   # rótulo do grafo de cada documento
ITERACOES_WL = 2              # profundidade do Weisfeiler-Lehman
FOLDS = 5

# ---------------------------------------------------------------- LLM (passo 9, opcional)
# provedor: "mock" (sem rede, para testar o encanamento) ou "openai_compat"
# (qualquer API compatível com o formato OpenAI: Groq, Maritaca, Gemini etc.;
#  confira a base_url na documentação do provedor).
LLM_PROVEDOR = "mock"
LLM_BASE_URL = ""             # ex.: "https://api.groq.com/openai/v1"
LLM_MODELO = ""               # ex.: nome do modelo no provedor
LLM_CHAVE_ENV = "LLM_API_KEY" # nome da variável de ambiente com a chave
LLM_TEMPERATURA = 0.0
LLM_REPETICOES = 1            # >1 para medir variância entre execuções
LLM_CONDICOES = ["B0", "B1", "B1p", "B2", "B2_semdef", "B2p", "B3"]
LLM_MAX_AFIRMACOES = None     # limite para testes (None = todas)
LLM_CONTRAFACTUAL = True      # também roda pares mínimos com o sexo do perpetrador trocado
CONTRAFACTUAIS_CSV = RAIZ / "dados" / "anotacao" / "contrafactuais.csv"  # só linhas com revisado=sim
