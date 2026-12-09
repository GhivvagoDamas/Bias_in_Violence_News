# Experimento — viés em notícias de violência (versão só portais de texto)

Um notebook só: `experimento_noticias.ipynb`. Rode as células de cima para baixo.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter lab experimento_noticias.ipynb
```

1. **Primeiro rode com `MODO_EXEMPLO = True`** (já vem assim). O notebook gera 48 notícias
   sintéticas num espelho local, sem acessar a internet, simula a anotação e roda tudo. As
   saídas vão para `trabalho_exemplo/` e não são resultado de pesquisa.
2. **Depois, para os dados reais:** ponha as URLs em `urls.csv` (coluna `url`; outras colunas
   são guardadas só para rastreio), defina `MODO_EXEMPLO = False`, preencha seu e-mail em
   `USER_AGENT` e rode até a prévia (1c). Revise a prévia, defina `CONFIRMO_COLETA = True` e
   continue. Tudo vai para `trabalho/`.
3. Na seção ✍️, preencha `trabalho/anotacao/eventos.csv` e `interpretacoes.csv` e siga a
   partir do passo 4.

Arquivos que você pode editar:

| arquivo | para quê |
|---|---|
| `urls.csv` | as notícias a coletar |
| `ontologia/definicoes.csv` / `referencias.csv` | as definições (e suas fontes) que sustentam cada tripla |
| `ontologia/marcadores.csv` | os padrões linguísticos automáticos |
| `ontologia/bias_ontology_v0.5.ttl` | a ontologia |
| `schema_noticias.json` | o contrato do registro coletado (v1.1, o mesmo de antes) |

Nesta versão ficaram de fora vídeos, redes sociais e o experimento com LLM. O pacote
anterior (`bias_experimento.zip`) continua com eles.

## Grupo de comparação sintético (controle nulo)

`USAR_GRUPO_SINTETICO = True` (configuração) cria, para cada notícia real, um gêmeo em que **só o sexo do perpetrador muda**, usando as regras de `regras_grupo_sintetico.json` (uma lista de trocas por notícia, já escrita para as 22 notícias atuais). A sua anotação é copiada para o gêmeo (`anotacao/eventos_sintetico.csv` e `interpretacoes_sintetico.csv`); você não anota nada a mais.

- Os sintéticos têm id `sint-<id>`, domínio `grupo-sintetico.invalid`, aviso `SINTETICO` e ficam em `1_coleta/registros_sinteticos.jsonl`, separados dos reais.
- **Resultado correto:** 7c com diferença 0 em todos os atributos e passo 8 sem acerto acima do acaso (a acurácia pode ficar *abaixo* de 0,5, porque o gêmeo de cada notícia de teste está no treino com o rótulo oposto). Qualquer diferença indica vazamento do sexo no pipeline.
- **Não prova nem refuta viés.** A existência do viés no corpus real é descrita pelos passos 3–6 (marcadores, mecanismos confirmados, CQ01, CQ09). A comparação de verdade exige notícias reais com perpetradores homens.
- Notícia nova sem regras fica sem gêmeo (o notebook avisa). Para incluí-la, acrescente as trocas dela no JSON.
