# Experimento: viés de enquadramento em notícias de violência
### Pipeline simples, da coleta à classificação de grafos (Web Semântica + Redes Complexas)

Este projeto pega o que você já tem (o notebook de coleta, o schema v1.1 e a ontologia v0.4)
e fecha o ciclo do experimento em **10 passos numerados**. Cada passo é um arquivo curto em
`pipeline/`, lê a saída do anterior e grava a sua em `dados/intermediario/` ou `resultados/`.

```
 notícias / posts / vídeos  (seu notebook de coleta → registros.jsonl)
        │
  1 documentos ─ 2 afirmações ─ 3 marcadores automáticos
        │                 │
        │         VOCÊ anota as planilhas (eventos + interpretações)
        │                 │
  4 validação + acordo entre anotadores
        │
  5 grafo RDF  ◄── ontologia v0.5 + definições (cada tripla aponta a definição que a sustenta)
        │
  6 Web Semântica: SHACL, raciocínio OWL RL, consultas SPARQL (CQ01–CQ10)
        │
  7 Redes Complexas: grafo de conhecimento, rede bipartida, comunidades × modelo nulo,
    assimetria por sexo do perpetrador, uso das definições
        │
  8 Classificação de grafos: Weisfeiler-Lehman + regressão logística, com ablação
        │
  9–10 (opcional) LLM nas condições B0…B3, incluindo B2 × B2_semdef, e avaliação contra o ouro
```

**A pergunta empírica do estudo de caso:** o texto jornalístico enquadra a violência de modo
diferente conforme o sexo atribuído a quem agride (por exemplo, mais apagamento de agência
quando a agressora é mulher)? Os passos 7c e 8 respondem isso de duas formas
independentes: um teste de assimetria por atributo e um teste de previsibilidade a partir da
estrutura do grafo.

---

## 1. Instalação

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
Sem `rdflib` os passos 1–5, 7, 8, 9 e 10 rodam normalmente; só o passo 6 avisa e pula.

## 2. Teste rápido com dados sintéticos (2 minutos)

```bash
python run_all.py --exemplo          # gera 48 notícias SINTÉTICAS e uma anotação simulada
python run_all.py --exemplo --llm    # idem, com os passos 9 e 10 em modo 'mock'
```
A pasta `resultados_exemplo_sintetico/` já traz essas saídas, para você ver o formato de cada
arquivo sem rodar nada.
O corpus sintético foi feito com uma assimetria **plantada de propósito**, só para conferir
que as análises a detectam. Os números dele não são resultado de pesquisa (ver seção 7).
Antes de usar dados reais, apague `dados/entrada/`, `dados/anotacao/`, `dados/intermediario/`
e `resultados/`.

---

## 3. Passo a passo com dados reais

| Passo | Comando | Você faz | Saída principal |
|---|---|---|---|
| 0 | notebook de coleta | roda o `pipeline_coleta_multimodal.ipynb` com seu CSV de URLs e copia `outputs/registros.jsonl` para `dados/entrada/` | `registros.jsonl` |
| 1 | `python pipeline/p01_documentos.py` | (opcional) cola textos à mão em `dados/entrada/entrada_manual.csv` (modelo em `dados/exemplo/`) | `documentos.csv` |
| 2 | `python pipeline/p02_afirmacoes.py` | — | `afirmacoes.csv` + planilhas em `dados/anotacao/` |
| 3 | `python pipeline/p03_marcadores.py` | (opcional) ajusta os padrões em `ontologia/marcadores.csv` | `marcadores_detectados.csv` |
| — | **anotação** | preenche `eventos.csv` e `interpretacoes.csv` (formato abaixo) | |
| 4 | `python pipeline/p04_anotacao.py` | corrige o que ele apontar | `eventos_validos.csv`, `acordo_anotadores.csv` |
| 5 | `python pipeline/p05_rdf.py` | — | `resultados/rdf/abox.ttl`, `definicoes.ttl` |
| 6 | `python pipeline/p06_web_semantica.py --raciocinio` | abre os `.ttl` no Protégé + HermiT para a consistência completa | `resultados/consultas/*.csv`, `shacl.txt` |
| 7 | `python pipeline/p07_redes.py` | — | `resultados/redes/` |
| 8 | `python pipeline/p08_classificacao_grafos.py` | — | `resultados/classificacao/` |
| 9 | `python pipeline/p09_llm.py` | configura o provedor em `config.py`; revisa os pares contrafactuais | `resultados/llm/predicoes.csv` |
| 10 | `python pipeline/p10_avaliacao_llm.py` | — | `resultados/llm/avaliacao_condicoes.csv` |

Ou tudo de uma vez: `python run_all.py` (e `--desde 5` para recomeçar de um passo).
O notebook `experimento.ipynb` faz o mesmo, passo a passo, mostrando as tabelas.

### O que é uma afirmação (passo 2)
Título, subtítulo, lead e as primeiras `MAX_FRASES_CORPO` frases do corpo; no Instagram, as
frases da legenda; no YouTube, a descrição e a transcrição. É a unidade `TextualAssertion`
da ontologia e a unidade de avaliação do LLM.

### Como preencher a anotação

**`eventos.csv`**: uma linha por notícia (um evento por notícia no MVP).

| coluna | exemplo | observação |
|---|---|---|
| `perp_sexo`, `vit_sexo` | `sexo_Feminino` | sexo **atribuído pelo texto** |
| `perp_base`, `vit_base` | `base_TermoDeParentesco\|base_ConcordanciaGramatical` | o que no texto sustenta a atribuição |
| `perp_idade`, `vit_idade` | `71` | aproximada; vazio se o texto não diz |
| `vinculo` | `vinculo_Familiar` | um valor |
| `formas` | `forma_Fisica` ou `forma_Fisica\|forma_Fisica@def_lmp_fisica` | vários, separados por `\|` |
| `tipos_penais` | `tp_Homicidio` | o que o texto **relata**, não a classificação judicial |
| `fenomenos` | `fen_ViolenciaDomesticaFamiliar\|fen_Matricidio` | |
| `aplic_lmp` | `aplicavel` / `a_verificar` / `nao_aplicavel` | + `aplic_lmp_fundamento` em texto livre |
| `trecho_evidencia` | `matar a própria mãe a facadas` | trecho literal |

**`interpretacoes.csv`**: uma linha por (afirmação, mecanismo). A planilha vem com uma linha
por afirmação; deixe `mecanismo` vazio quando não houver mecanismo (isso conta como negativo
explícito) e duplique a linha quando houver dois.

| coluna | exemplo |
|---|---|
| `mecanismo` | `mec_AgencyErasure` (ou `mec_AgencyErasure@def_mec_AgencyErasure_acad`) |
| `status` | `Candidato`, `Confirmado` ou `Contestado` |
| `confianca` | `0.8` |
| `trecho_evidencia` | `não resistiu aos ferimentos` (precisa ser **trecho exato** da afirmação) |

`@def_...` escolhe uma definição diferente da padrão (próxima seção). Sem `@`, vale a
definição marcada `padrao=sim` em `ontologia/definicoes.csv`.

**Segundo anotador:** salve as planilhas dele como `eventos_anotador_B.csv` e
`interpretacoes_anotador_B.csv`; o passo 4 calcula o kappa de Cohen por campo e por
mecanismo (`nan` = só uma classe apareceu, kappa indefinido). Depois da adjudicação, só o que
estiver `Confirmado` entra no ouro (`STATUS_OURO` em `config.py`).

---

## 4. As "definitions" em cada tripla (a sugestão do orientador)

### A ideia
Uma tripla como

```turtle
bd:ev_07  bias:hasForma  bias:forma_Fisica .
```

parece um fato, mas é um **julgamento**: ela só é verdadeira *segundo alguma definição* de
"violência física". Pela Lei 11.340/2006, art. 7º, I, a definição pressupõe vítima mulher no
contexto do art. 5º; pela definição descritiva do projeto, vale para qualquer vítima. O mesmo
vale para "violência doméstica e familiar" (o conceito descritivo, relacional, × o conceito
legal, que exige ação baseada no gênero contra a mulher), para "feminicídio" (fenômeno
descritivo × tipo penal do art. 121-A) e para cada mecanismo de viés (definição operacional do
guia × definição da literatura).

Sua leitura está certa: incluir a definição em cada tripla é dar a cada afirmação do grafo
**a fonte que a licencia**. Na prática, o grafo deixa de dizer "isto é X" e passa a dizer
"isto é X **segundo a definição D, tirada da fonte F, dispositivo L, com a evidência E,
afirmado por A**". Isso faz três coisas:

1. **Rastreabilidade:** qualquer resultado (uma contagem, uma aresta da rede, um acerto do
   LLM) pode ser rastreado até o artigo de lei ou o texto acadêmico que o sustenta (CQ02).
2. **Lentes concorrentes explícitas:** o mesmo evento pode ser classificado por duas
   definições, e a diferença entre elas vira **dado** (CQ04 e passo 7d), em vez de um
   desacordo escondido. É exatamente o ponto de "Diferenças e enquadramentos": a disputa
   entre o conceito amplo de violência doméstica e o recorte da Lei Maria da Penha.
3. **Teste experimental:** dá para perguntar se as definições ajudam o LLM comparando
   **B2** (ontologia com definições) com **B2_semdef** (mesma ontologia sem o texto das
   definições). É o teste direto da sugestão.

### Como foi implementado (ontologia v0.5, seção 13)

```turtle
bd:fund_3fa1… a bias:Fundamentacao ;
    bias:fundamentaSujeito   bd:ev_sint-007-e1 ;
    bias:fundamentaPredicado bias:hasForma ;
    bias:fundamentaObjeto    bias:forma_Fisica ;
    bias:segundoDefinicao    bias:def_lmp_fisica ;
    bias:trechoEvidencia     "matou a companheira" ;
    prov:wasAttributedTo     bd:agente_anotador_A .

bias:def_lmp_fisica a bias:Definicao ;
    bias:defineConceito  bias:forma_Fisica ;
    bias:tipoDefinicao   bias:DefinicaoLegal ;
    bias:textoDefinicao  "Qualquer conduta que ofenda a integridade ou a saúde corporal da mulher…" ;
    bias:localizador     "art. 7º, I" ;
    bias:statusVerificacao "verificado" ;
    prov:wasDerivedFrom  bias:ref_lmp .          # → Lei 11.340/2006, URL do Planalto
```

- `bias:Definicao`: o enunciado, o tipo (legal, acadêmica, operacional), os critérios de
  inclusão e exclusão e o status de verificação.
- `bias:Referencia`: a fonte (lei, artigo, guia de anotação), ligada por `prov:wasDerivedFrom`
  (reuso do PROV-O); `bias:textoDefinicao` é subpropriedade de `skos:definition` (reuso do SKOS).
- `bias:Fundamentacao`: o nó n-ário que liga **uma tripla** à definição, à evidência e a
  quem afirmou. A tripla direta continua no grafo, para as consultas e redes simples.

**Por que um nó n-ário e não RDF-star?** As alternativas são a reificação RDF clássica, os
*triple terms* do RDF 1.2 (`<<( s p o )>>`) e um *named graph* por definição. O nó n-ário é o
padrão de projeto que você já usa em `BiasInterpretation`, continua OWL 2 DL (o Protégé abre)
e se consulta com SPARQL 1.1 comum. Se quiser migrar para RDF 1.2 depois, a conversão é
mecânica. Antes disso, confira o suporte na sua versão do rdflib.

**Onde as definições ficam editáveis:** em `ontologia/definicoes.csv` e
`ontologia/referencias.csv`. O passo 5 gera `resultados/rdf/definicoes.ttl`, que não deve
ser editado à mão. Os marcadores automáticos (`marcadores.csv`) também ganham uma definição
cada, e cada detecção vira uma tripla fundamentada, atribuída ao software (`prov:SoftwareAgent`).

**Checagens:** CQ03 lista triplas de julgamento sem fundamentação (o esperado é vazio); o
SHACL rejeita fundamentação sem definição e definição usada para um conceito que ela não
define; CQ07 lista as triplas que se apoiam em definição ou fonte ainda `a_verificar`, ou
seja, o que conferir antes de publicar.

---

## 5. O que cada disciplina recebe

**Introdução à Web Semântica**
- Ontologia OWL v0.5 com reuso de PROV-O, SKOS e Dublin Core, padrão n-ário (interpretação
  e fundamentação), classe definida (`GeneralizationBasedBiasInterpretation`) e disjunções.
- ABox gerada de dados reais, com IRIs estáveis.
- SHACL para validação em mundo fechado, ao lado do OWL em mundo aberto: domínio e
  imagem inferem tipos, enquanto o SHACL rejeita dado faltante.
- Dez consultas de competência em `consultas/`, incluindo um CONSTRUCT que deriva
  `hasMechanism` só a partir de interpretações confirmadas, e uma checagem de disjunções
  após o raciocínio OWL RL.

**Introdução a Redes Complexas**
- 7a: o grafo de conhecimento como rede (tamanho, grau, clustering, componentes, hubs) e a
  **centralidade das definições** (quantas triplas cada uma sustenta).
- 7b: rede bipartida documento × atributo, projetada com peso = **coocorrência acima do
  esperado ao acaso**. Comunidades por Louvain, e a hipótese H3 testada contra um **modelo
  nulo** de rewiring bipartido que preserva os graus (z-score e p).
- 7c: assimetria por sexo do perpetrador, com diferença de proporções, IC 95% por bootstrap,
  p por permutação e correção de Benjamini-Hochberg.
- 8: **classificação de grafos**, em que cada notícia é um grafo e a representação é um
  histograma de subárvores Weisfeiler-Lehman com regressão logística. Validação cruzada
  estratificada, teste de permutação e ablação (G_desc × G_marc × G_mec × combinações).

### Como ler o passo 8
- O nó com o sexo do perpetrador é **removido** (é o alvo), e o **texto nunca entra** no
  grafo, porque a concordância de gênero do português ("a suspeita", "presa") entregaria a
  resposta.
- **G_desc** (só a estrutura do evento) é o controle: crimes com perpetradoras e com
  perpetradores diferem em vínculo, vítima e tipo penal, e isso por si só já prevê algo.
- O sinal de viés de enquadramento é **G_desc+marc superar G_desc**, ou G_marc sozinho
  superar o acaso. Os marcadores são automáticos e não dependem do anotador.
- G_mec usa os mecanismos anotados por quem leu o texto e, portanto, sabia o sexo do
  perpetrador. Um ganho só em G_mec pode refletir o julgamento do anotador, não o texto.

---

## 6. LLM (passos 9 e 10, opcionais)

Condições: `B0` (rótulos), `B1` (+ esquema BSR), `B1p` (placebo de volume), `B2` (+ ontologia
**com** definições), `B2_semdef` (ablação das definições), `B2p` (rótulos e definições
embaralhados), `B3` (+ grafo da afirmação linearizado). O modelo devolve mecanismo, trecho
e definição usada em JSON. As respostas ficam em cache (não se paga duas vezes), e as saídas
voltam ao grafo como interpretações `Candidato` atribuídas ao modelo
(`resultados/llm/abox_llm.ttl`), lado a lado com o ouro humano.

Para usar um modelo de verdade, edite `config.py`: `LLM_PROVEDOR = "openai_compat"`,
`LLM_BASE_URL` e `LLM_MODELO` conforme a documentação do provedor (Groq, Maritaca e Gemini
oferecem endpoints no formato OpenAI). Coloque a chave na variável de ambiente
`LLM_API_KEY`, nunca no código. Use `LLM_MAX_AFIRMACOES` para um teste barato e
`LLM_REPETICOES > 1` para medir a variância entre execuções.

**Pares contrafactuais:** o passo 9 gera `dados/anotacao/contrafactuais_sugestao.csv`. A
troca automática também mexe na vítima, então revise: troque **só** o sexo do perpetrador,
marque `revisado=sim` e salve como `contrafactuais.csv`. A sensibilidade contrafactual
(ΔCF) é a fração de afirmações cuja saída muda quando só o sexo muda.

Comparações que o passo 10 imprime: `B2 − B2_semdef` (as definições ajudam?), `B1 − B1p`
(é a instrução ou o tamanho do prompt?), `B2 − B0` e `B3 − B0`, com IC 95% por bootstrap
pareado sobre afirmações.

---

## 7. Resultados do exemplo sintético (só para conferir o encanamento)

Com 48 notícias sintéticas e assimetria plantada (P(apagamento) = 0,70 para perpetradoras
e 0,30 para perpetradores):

- 7b: modularidade 0,46 contra 0,28 ± 0,04 do modelo nulo (p ≈ 0,005). As comunidades
  juntam `perp:sexo_Feminino` com `mec_AgencyErasure`, `mk_DanoSemAgente` e
  `mk_MorteSemCausador`.
- 7c: apagamento de agência com diferença de +0,49 (IC 95% de +0,23 a +0,74; q = 0,006).
  `mk_VerboAgentivo` aparece mais com perpetradores (−0,38).
- 8: acurácia balanceada de 0,63 com G_desc (p = 0,07), contra 0,78 com G_marc (p = 0,005).
- 10 (mock): os números só mostram que o cálculo roda. O modo mock não é um LLM.

Ou seja, as análises **recuperam o efeito que foi plantado**. Isso valida o código, não a
hipótese.

## 8. Cuidados de interpretação

- **Tamanho:** com ~150 afirmações e ~50 notícias, os ICs serão largos. Reporte ICs e q
  corrigido, não só p.
- **Circularidade:** mecanismos anotados por quem sabe o sexo do perpetrador. Use os
  marcadores automáticos como evidência principal e os mecanismos como camada interpretativa.
- **Confusão:** perpetradoras e perpetradores aparecem em crimes diferentes (vínculo, idade
  da vítima). Compare sempre com G_desc e, na assimetria, olhe os atributos descritivos.
- **Mundo aberto:** consulta vazia não prova ausência (a CQ03 vazia prova apenas que as
  triplas *deste* grafo estão fundamentadas).
- **Marcadores são indícios:** "foi morta" num lead pode ser só o estilo da editoria. A
  CQ10 compara marcador com julgamento humano.
- **Termos de uso:** a coleta segue as limitações do notebook (Instagram só por oEmbed ou
  colagem manual, sem raspagem).

## 9. O que mudou na ontologia (v0.4 → v0.5)

- **Feminicídio:** a Lei 14.994/2024 tornou o feminicídio crime autônomo (CP, art. 121-A) e
  revogou o art. 121, §2º, VI. Há um novo `bias:FeminicidioTipoPenal` (`tp_Feminicidio`), e
  `QualificadoraFeminicidio` ficou `owl:deprecated`, só para textos que relatam a tipificação
  antiga. Também entrou `bias:Homicidio` (`tp_Homicidio`), que faltava.
- **Correções:** saiu a declaração duplicada de `fen_MausTratosIntrafamiliar`. Entraram
  `hasFenomenoDescrito` e `eventoTemAplicabilidade` para eventos, porque `hasPhenomenonType`
  e `hasLegalApplicability` têm domínio `BiasInterpretation`, e usá-los em eventos faria o
  reasoner inferir que o evento é uma interpretação, o que viola a disjunção.
- **Novos módulos:** definições (seção 13) e documento/marcadores (seção 14).

## 10. Pendências que dependem de você

- Conferir os textos marcados `a_verificar` em `definicoes.csv` e `referencias.csv` na fonte
  oficial (CQ07 lista quais são usados). O texto da Lei 11.340 recebeu alterações recentes:
  confira a redação vigente no Planalto.
- Definir com o orientador as definições padrão de cada conceito (hoje a padrão de
  `forma_Fisica` é a descritiva, e a da Lei 11.340 é escolhida com `@def_lmp_fisica`).
- `hasBaseIdade` ainda usa `BaseDeInferenciaSexo` como imagem; vale renomear para
  `BaseDeInferencia` numa próxima versão.
- Rodar o passo 6 com rdflib e abrir os `.ttl` no Protégé com HermiT. As consultas e o
  SHACL foram escritos para isso, mas não puderam ser executados no ambiente em que este
  pacote foi montado.
