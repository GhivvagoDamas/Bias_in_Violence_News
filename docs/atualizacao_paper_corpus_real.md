# Atualização do artigo — aplicação ao corpus real

> **Como usar este arquivo.** Cada bloco indica a seção do artigo (PDF de 06/12/2026) que ele substitui ou complementa. Os trechos estão prontos para colar. Os comentários entre `[[ ]]` são notas para você e devem ser apagados.
>
> **Base dos números.** Rodada real com 22 notícias, `STATUS_OURO = {"Confirmado"}` e grupo sintético desligado. Reproduzi a rodada a partir das suas planilhas, e os resultados coincidem com os arquivos enviados (`7b_comunidades.json`, `7a_hubs.csv`, `7a_definicoes_mais_usadas.csv`). Os números do controle nulo vêm de uma segunda rodada com as mesmas planilhas e `USAR_GRUPO_SINTETICO = True`. As contagens de CQ04, CQ05, CQ07 e CQ10 foram calculadas a partir dos mesmos arquivos. Confira-as com `resultados/consultas/*.csv`, que não vieram no envio.

---

## Resumo / Abstract — frase final a acrescentar

[[Inserir antes de "Esses resultados validam o pipeline..."; ajuste a frase final do resumo para não contradizer o novo trecho.]]

**PT.** Aplicado a um corpus real de 22 notícias brasileiras com perpetradoras, o pipeline produziu um grafo conforme ao SHACL, com 200 triplas fundamentadas. As comunidades de atributos não superaram o modelo nulo ($Q = 0{,}43$ contra $0{,}37$; $z = 1{,}51$; $p = 0{,}08$) e refletem sobretudo o tipo de caso. Um grupo de comparação sintético, que troca apenas o sexo do perpetrador, confirmou que o pipeline não introduz assimetrias. A comparação por sexo do perpetrador exige um corpus real com perpetradores.

**EN.** Applied to a real corpus of 22 Brazilian news reports with female perpetrators, the pipeline produced a SHACL-conformant graph with 200 grounded triples. Attribute communities did not exceed the null model ($Q = 0.43$ vs. $0.37$; $z = 1.51$; $p = 0.08$) and mainly reflect the type of case. A synthetic comparison group that swaps only the perpetrator's sex confirmed that the pipeline introduces no asymmetry. Comparing by perpetrator sex requires a real corpus that includes male perpetrators.

---

## Seção 4.1 — substituir o último parágrafo ("O corpus real é composto por...")

[[O texto atual termina em "coletadas de com o critério". O primeiro parágrafo da 4.1 ainda cita Instagram e YouTube; nesta versão a coleta foi restrita a portais de texto. Sugestão para a frase inicial: "A coleta é feita por um notebook que recebe uma lista de URLs de portais de notícias e grava um registro JSON por notícia, validado contra um esquema."]]

O corpus real é composto por notícias brasileiras de portais jornalísticos sobre violência doméstica e familiar em que o texto atribui a agressão a uma mulher. As URLs foram selecionadas manualmente, por busca, entre publicações de 2020 a 2026. Das 25 URLs listadas, 22 foram coletadas e 3 estavam indisponíveis no momento da coleta. As 22 notícias vêm de 10 veículos: g1 (8), Record/R7 (4), CNN Brasil (3) e um texto de cada um dos demais (Folha de S.Paulo, Band, A Gazeta, Gazeta Digital, Campo Grande News, Portal Correio e Jornal da Comarca). Sete páginas acompanham um vídeo, mas apenas o texto publicado foi analisado. Dois pares de notícias tratam do mesmo caso em veículos diferentes: um deles com certeza (Pinheiros, ES) e o outro provavelmente (Nova Iguaçu, RJ). Os pares foram mantidos porque a variação entre veículos sobre um mesmo fato é ela própria objeto de interesse, mas por isso o corpus descreve cerca de 20 eventos distintos.

Como o corpus contém apenas perpetradoras, ele permite descrever como esses casos são noticiados, mas não comparar perpetradoras e perpetradores (RQ3). Para validar essa comparação sem introduzir efeitos, foi construído um grupo de comparação sintético, descrito na Seção 4.5.

---

## Seção 4.2 — parágrafo a acrescentar ao final

No corpus real, a anotação de eventos foi feita pelo autor, sem segundo anotador até o momento; por isso, não há medida de acordo para esse corpus. Para os mecanismos, foi feita uma pré-anotação assistida por um modelo de linguagem, que sugeriu 32 pares (afirmação, mecanismo), sempre com o trecho literal de evidência. Essas sugestões foram registradas com status `Candidato` e autoria própria (`claude_sugestao`). Como apenas interpretações `Confirmado` entram nas análises, nenhuma delas entrou nos resultados das Seções 5.5.2 e 5.5.3. Segmentos que não são texto jornalístico (propaganda, links, menus) foram marcados como ruído de extração; legendas de foto foram mantidas, por serem texto editorial.

[[Esta divulgação é necessária porque a Seção 2.3 afirma que "a ontologia e as anotações são construídas manualmente". Depois que você confirmar ou contestar cada sugestão, troque o parágrafo por: "As 32 sugestões foram revisadas pelo autor: X confirmadas, Y contestadas". As revisões do eventos.csv (notas "Revisão: ...") também foram feitas com assistência; se preferir, acrescente "revisada com apoio de um modelo de linguagem" à primeira frase.]]

---

## Seção 4.5 — parágrafo a acrescentar ao final

**Grupo de comparação sintético (controle nulo).** Para verificar se o pipeline pode, por si só, produzir diferenças entre os sexos do perpetrador, cada notícia real recebe uma cópia em que apenas as referências a quem agride são trocadas para o masculino ("Mãe é presa" → "Pai é preso"; "a suspeita" → "o suspeito"; prenomes substituídos). A vítima, os fatos, a ordem das frases e o enquadramento permanecem idênticos. As trocas são definidas por regras revisadas manualmente para cada notícia. A anotação é copiada sem alteração, exceto pelo sexo do perpetrador. As cópias recebem identificador e domínio próprios e são marcadas como sintéticas em todo o grafo. Como os textos dos dois grupos são idênticos, o resultado correto é a ausência de diferença: assimetria nula em todos os atributos e classificação não superior ao acaso. Qualquer diferença indicaria vazamento do sexo do perpetrador por alguma etapa, como um marcador sensível à concordância de gênero. O grupo valida o pipeline, mas não oferece evidência sobre o noticiário.

---

## Seção 5.5 — substituir o placeholder "[Resultados das mesmas análises sobre o corpus real...]"

### 5.5 Aplicação ao corpus real

#### 5.5.1 Corpus e anotação

As 22 notícias foram segmentadas em 190 afirmações. Sete afirmações eram ruído de extração e seis eram legendas de foto. Todas as perpetradoras foram identificadas no texto, por termo explícito (17), termo de parentesco (14) ou concordância gramatical (6); uma notícia pode ter mais de uma base. As vítimas se dividem igualmente entre os sexos (11 e 11), mas de forma muito associada ao vínculo (Tabela 4). Os casos com vínculo familiar são, na maioria, agressões de mães contra filhos homens, e os casos com vínculo afetivo são, na maioria, agressões entre mulheres em relação íntima.

**Tabela 4.** Perfil dos eventos anotados no corpus real (n = 22).

| Atributo | Distribuição |
|---|---|
| Vínculo × sexo da vítima | familiar com vítima masculina 10; familiar com vítima feminina 4; afetivo com vítima feminina 6; afetivo com vítima masculina 1; ausente 1 |
| Vítimas menores de 18 anos | 13 (de 5 meses a 12 anos) |
| Desfecho | 7 mortes, 1 tentativa de homicídio relatada, 14 agressões não letais |
| Formas de violência | física 22; psicológica 3; negligência 3; abuso emocional 2; patrimonial 1 |
| Tipo penal relatado pelo texto | nenhum 14; feminicídio 3; maus-tratos 3; lesão corporal 2; homicídio 1 |
| Fenômeno | violência doméstica e familiar 21; maus-tratos intrafamiliares 12; feminicídio 1; matricídio 1 |
| Aplicabilidade da Lei 11.340 | aplicável 6; a verificar 3; não aplicável 13 |

Em 14 das 22 notícias, o texto não informa a tipificação penal. As seis notícias com aplicabilidade da Lei 11.340 são casos de violência entre mulheres em relação íntima de afeto, o que ilustra que a aplicabilidade depende do sexo da vítima e do vínculo, e não do sexo de quem agride.

#### 5.5.2 RQ1: representação e rastreabilidade

O passo 5 gerou 3.686 triplas de instâncias e 200 nós de fundamentação: 44 para sexo atribuído, 37 para formas, 35 para fenômenos, 32 para mecanismos (candidatos), 22 para vínculos, 21 para marcadores e 9 para tipos penais. O grafo foi considerado conforme pelo SHACL. Das 31 definições, 20 foram usadas (CQ05). A CQ04 encontrou 6 triplas sustentadas por duas definições concorrentes. Em todos os casos, trata-se da violência física contra mulher em relação íntima, registrada pela definição descritiva e pela do art. 7º, I, da Lei 11.340. A CQ07 mostrou que 48 triplas se apoiam em definições ou referências ainda marcadas como "a verificar". As principais são as definições de vínculo familiar (14), de maus-tratos intrafamiliares (12) e de vínculo afetivo (7), além das definições do Código Penal para lesão corporal, maus-tratos e homicídio. Essas são, portanto, as prioridades de conferência dos textos de referência.

[[Confira com resultados/consultas/CQ03.csv, CQ04, CQ05 e CQ07 e ajuste a numeração das CQs se a do notebook for diferente da Tabela 2.]]

A aplicação a textos reais expôs três lacunas do vocabulário, registradas apenas em notas porque a ontologia não tem valores para elas:
- a tentativa de feminicídio relatada em um depoimento;
- a tipificação como tortura;
- a violência vicária: em uma notícia, o crime é associado à perda da guarda, e em outra, a agressão ao filho é usada para chantagear o pai.

O registro de mesmo caso em dois veículos mostrou o uso previsto do módulo de definições: o mesmo fato é noticiado como "homicídio" pelo g1 e como "feminicídio" por A Gazeta, que informa a autuação. A divergência aparece no grafo como dois tipos penais distintos para eventos equivalentes, cada um ligado à sua definição, e não como erro de anotação.

#### 5.5.3 RQ2: estrutura de comunidades

Tratado como rede, o grafo de conhecimento tem 679 nós e 1.616 arestas em um único componente, com grau médio 4,8, densidade 0,007 e coeficiente de agrupamento médio 0,53. Os nós de maior grau são o sexo feminino (67), a forma física (52) e a definição de sexo atribuído pelo texto, que sustenta 44 triplas.

Na rede documento × atributo, o sexo do perpetrador foi excluído por estar presente em todas as notícias. Os mecanismos também não entraram, por não haver interpretações confirmadas. A projeção resultou em três comunidades (Figura 7), com modularidade $Q = 0{,}431$. Nas 200 redes nulas, a média foi $0{,}369$ (desvio-padrão $0{,}041$), o que corresponde a $z = 1{,}51$ e $p = 0{,}080$. A estrutura de comunidades, portanto, não se distingue com segurança do que a distribuição de graus produz.

As três comunidades correspondem a tipos de caso:
1. **Violência entre parceiras:** vínculo afetivo, vítima feminina, feminicídio, formas psicológica e patrimonial, lesão corporal. Junto a elas aparecem os marcadores de verbo agentivo, motivação passional e demonização.
2. **Maus-tratos contra crianças:** vínculo familiar, vítima masculina, maus-tratos, negligência e abuso emocional, sem nenhum marcador.
3. **Casos letais:** homicídio e matricídio, com os marcadores de morte sem causador, dano sem agente e simetrização.

A terceira comunidade sugere que, neste corpus, as construções sem agente e a "discussão" acompanham o desfecho fatal: noticiar uma morte favorece "não resistiu aos ferimentos". Essa associação não depende de quem agride, mas é baseada em poucos documentos, um deles duplicado.

**Figura 7.** Rede de coocorrência excedente entre atributos no corpus real (n = 22). Cores indicam as comunidades de Louvain. [[usar `7b_rede_atributos.png`]]

#### 5.5.4 Marcadores e mecanismos candidatos

Os marcadores automáticos apareceram em 19 das 190 afirmações (21 ocorrências; Tabela 5). O mais frequente foi o verbo agentivo, concentrado nos títulos (6 de 10). Uma leitura descritiva dos títulos, sem anotação, mostra o mesmo padrão:
- a perpetradora é o sujeito gramatical em 19 dos 22 títulos;
- 11 títulos a identificam pelo papel de mãe;
- 11 destacam a prisão ("é presa");
- dois títulos centram a vítima ("morre após ser esfaqueada", "é morta a facada pela companheira"), ambos de casos letais entre mulheres;
- o título restante tem como sujeito a policial que agride a mãe presa.

**Tabela 5.** Marcadores automáticos no corpus real e coincidência com interpretações candidatas.

| Marcador | Ocorrências | Notícias | Afirmações com candidato |
|---|---:|---:|---:|
| Verbo agentivo | 10 | 8 | 3 |
| Simetrização | 5 | 3 | 5 |
| Morte sem causador | 2 | 2 | 2 |
| Motivação passional | 2 | 1 | 2 |
| Dano sem agente | 1 | 1 | 1 |
| Demonização | 1 | 1 | 0 |

As 32 interpretações candidatas estão em 30 afirmações de 14 notícias: 20 de enquadramento distorcido, em 11 notícias, e 12 de apagamento de agência, em 8 notícias. Sete delas estão em títulos. Os enquadramentos sugeridos mais recorrentes são:
- o conflito recíproco ("após briga sobre término", "durante uma discussão");
- o estado da agressora ("estaria embriagada", "alterada");
- a justificativa disciplinar ("como forma de castigo", "disciplina").

Todos os marcadores de simetrização, morte sem causador, dano sem agente e motivação passional coincidiram com uma interpretação candidata. Por outro lado, 19 das 30 afirmações com candidatos não têm nenhum marcador. Exemplos são "o menino se desequilibrou e caiu" e "Tainah levou sete facadas", nos quais o apagamento de agência é sintático e não é capturado pelas expressões regulares. Os candidatos ainda não foram revisados por humano e, por isso, são relatados apenas como hipóteses para a anotação.

#### 5.5.5 RQ3 e controle nulo

Sem perpetradores no corpus real, os passos 7c e 8 não podem ser executados com dados reais. Com o grupo de comparação sintético, o pipeline produziu o resultado esperado para um controle nulo:
- **Assimetria:** diferença de 0 em todos os 24 atributos, com $p = 1$ após a correção.
- **Marcadores:** idênticos entre cada notícia e sua cópia.
- **Comunidades:** os dois sexos do perpetrador ficaram isolados, sem coocorrência excedente com nenhum atributo.
- **Classificação de grafos:** acurácia balanceada entre 0,16 e 0,25 (AUC entre 0,05 e 0,16; $p = 1$), abaixo do acaso. Isso é esperado: cada notícia de teste tem no treino uma cópia idêntica com o rótulo oposto.

Esses resultados mostram que nenhuma etapa introduz o sexo do perpetrador por vazamento, condição necessária para interpretar uma assimetria futura com dados reais.

---

## Seção 6 — parágrafos a acrescentar

**O que o corpus real mostra.** A aplicação a notícias reais confirmou a viabilidade da representação. Todas as triplas de julgamento foram fundamentadas, o grafo foi conforme ao SHACL e as definições concorrentes e as divergências entre veículos ficaram explícitas. O uso real também revelou lacunas do vocabulário (tentativa de feminicídio, tortura, violência vicária) que o corpus sintético, construído a partir da própria ontologia, não poderia revelar. Quanto à estrutura, as comunidades não superaram o modelo nulo e acompanham o tipo de caso: violência entre parceiras, maus-tratos contra crianças e casos letais. Esse é o confundidor previsto na Seção 4.5. Antes de atribuir uma diferença de enquadramento ao sexo de quem agride, é preciso controlar o tipo de crime, o vínculo e o desfecho, já que a própria morte favorece construções sem agente.

**Perpetradoras como sujeito.** Nos títulos analisados, a perpetradora é quase sempre o sujeito gramatical, frequentemente identificada como mãe, e a prisão aparece em destaque. A literatura sobre apagamento de agência trata principalmente da violência masculina contra mulheres (Henley et al., 1995). Este corpus não permite afirmar se o padrão difere com perpetradores homens. Essa é exatamente a pergunta que a RQ3 deixa em aberto.

**Limitações do estudo real.** São 22 notícias, cerca de 20 eventos distintos, um único anotador e nenhum mecanismo confirmado. Com esse tamanho, o teste contra o modelo nulo tem pouco poder, e o $p = 0{,}08$ deve ser lido como inconclusivo, e não como ausência de estrutura. A seleção das notícias por busca manual e a restrição a perpetradoras definem um recorte de conveniência, não uma amostra do noticiário. A pré-anotação assistida por modelo de linguagem pode induzir o anotador, e por isso ela é registrada com autoria e status próprios e fica fora das análises até a revisão humana.

---

## Seção 7 — substituir "As respostas a essas perguntas para o noticiário real dependem da aplicação ao corpus real."

No corpus real de 22 notícias com perpetradoras, a RQ1 foi respondida afirmativamente: todos os julgamentos são rastreáveis à definição, à fonte e à evidência, e o uso real revelou lacunas do vocabulário. Para a RQ2, a estrutura de comunidades não superou o modelo nulo e refletiu o tipo de caso. A RQ3 permanece em aberto: o grupo de comparação sintético mostrou que o pipeline não produz assimetrias espúrias, mas a comparação exige notícias reais com perpetradores, idealmente pareadas por vínculo, tipo de vítima e desfecho.

Os próximos passos são:
- revisar as 32 interpretações candidatas e incluir um segundo anotador;
- ampliar a coleta com perpetradores homens;
- acrescentar à ontologia os valores ausentes (tentativa, tortura, violência vicária).

---

## Checklist antes de compilar

- [ ] Conferir CQ03 (esperado: vazio), CQ04, CQ05 e CQ07 em `resultados/consultas/`.
- [ ] Incluir `7b_rede_atributos.png` como Figura 7.
- [ ] Ajustar a 4.1: coleta só de portais de texto, sem Instagram/YouTube.
- [ ] Rever a Seção 2.3 ("anotações construídas manualmente") à luz da pré-anotação assistida.
- [ ] Depois de revisar os candidatos: rodar de novo e atualizar 5.5.3 e 5.5.4, porque os mecanismos confirmados entram na rede.
