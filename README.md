# Semantic-Structural Representation of Bias in Violence News

## Abstract

Bias labels say *whether* a text is biased, but not *how* its meaning produces bias or *under which definition* that judgement holds. This repository implements a representation in which every judgement about a news report on violence is a **grounded triple**, linked to the definition that licenses it, the source of that definition, the textual evidence and the agent that asserted it. The representation is an OWL ontology that reuses PROV-O and SKOS, is validated with SHACL and is queried with SPARQL competency questions. The resulting graph is then analysed with community detection against a degree-preserving null model, asymmetry tests and graph classification. On a synthetic corpus of 48 reports with planted effects, five injected faults were all detected, though no single verification layer detected all of them, and modularity exceeded the null model ($Q = 0.46$ vs. $0.28$; $z = 4.69$). Applied to 22 real Brazilian news reports with female perpetrators, the pipeline produced a SHACL-conformant graph with 200 grounded triples; attribute communities did not exceed the null model ($Q = 0.43$ vs. $0.37$; $p = 0.08$) and mainly reflect the type of case. A synthetic comparison group that swaps only the perpetrator's sex confirmed that the pipeline introduces no spurious asymmetry.

This is the final project for **SCC0283 – Introduction to the Semantic Web** and **SCC5882 – Complex Networks for Computer Science** (ICMC/USP, 2026).

**Keywords:** Discursive bias · Framing · Agency erasure · Ontology · OWL · SHACL · PROV-O · Provenance · Complex networks · Domestic violence · Brazilian Portuguese

* * *

> [!CAUTION]
> The pipeline was run with **Python 3.13** on CPU; no GPU is needed. The notebook expects `rdflib`, `owlrl` and `pyshacl` for the Semantic Web step (step 6) and skips it if they are missing. The real corpus deals with violence, including violence against children: the collected texts contain names of victims and suspects and are **not** distributed here.

## Research Questions

| | Axis | Question |
| --- | --- | --- |
| **RQ1** | Semantic Web | Can an ontology with a definitions module represent judgements about violence news and trace each one to the definition, source and evidence that support it? |
| **RQ2** | Complex Networks | Does the document × attribute network show community structure that chance does not explain? |
| **RQ3** | Case study | Does journalistic framing differ with the sex the text attributes to the perpetrator? |

## Data

Two corpora are used. The synthetic one validates the pipeline against effects of known size; the real one tests the representation on published news.

| | Synthetic corpus | Real corpus |
| --- | --- | --- |
| Origin | sentence templates with planted effects | 10 Brazilian news portals (g1, Record/R7, CNN Brasil, Folha, A Gazeta, among others) |
| Reports | 48 | 22 (from 25 URLs; 3 unavailable) |
| Perpetrator sex (as attributed by the text) | 29 female, 19 male | 22 female |
| Assertions | 265 | 190 |
| Grounding nodes | 588 | 200 |
| Instance triples | 8,563 | 3,647 |
| Annotators | 2, simulated | 1 (the author) |

**What is in this repository:** the URL list (`urls.csv`), the collection log, the human annotations (`dados/anotacao/`, without the auxiliary full-text columns), the ontology tables and the results. **What is not:** the collected texts and HTML, which stay in the local `trabalho/` folder and can be collected again from the URLs.

> [!NOTE]
> The 32 bias-mechanism interpretations in `dados/anotacao/interpretacoes.csv` were **suggested by a language model** and are stored with status `Candidato` and their own author (`claude_sugestao`). Only `Confirmado` interpretations enter the analyses, so none of them affects the reported results. Event annotation was done by the author.

## How to reproduce the experiments

> [!IMPORTANT]
> Collection respects `robots.txt`, keeps a minimum delay per domain and never bypasses paywalls, logins or CAPTCHAs. No language model takes part in collection or text extraction. Credentials, if any, go only in environment variables.

1. **Install the dependencies**

   ```bash
   git clone https://github.com/GhivvagoDamas/Bias_in_Violence_News.git
   cd Bias_in_Violence_News
   pip install -r requirements.txt
   ```

2. **Run the notebook in example mode** (synthetic pages, no network). This checks the whole pipeline end to end.

   ```bash
   jupyter lab experimento_noticias.ipynb
   ```

   Keep `MODO_EXEMPLO = True` in the configuration cell and run all cells. Outputs go to `trabalho_exemplo/`.

3. **Run it on the real corpus.** Set `MODO_EXEMPLO = False`, keep `urls.csv`, set `CONFIRMO_COLETA = True` in step 1c and run the collection. Then copy the annotations into the working folder and run the remaining steps:

   ```bash
   mkdir -p trabalho/anotacao
   cp dados/anotacao/*.csv trabalho/anotacao/
   ```

4. **Optional: the synthetic comparison group.** Set `USAR_GRUPO_SINTETICO = True` to create, for each real report, a twin in which only the perpetrator's sex is swapped (rules in `regras_grupo_sintetico.json`). This is a **null control**: the correct outcome is no difference at all.

> [!TIP]
> Each step writes its outputs to disk, so you can stop and resume. Step 4 validates the annotation sheets against the ontology vocabulary and lists every problem by file, row and column before anything is converted to RDF.

The modular script version used for the synthetic results in the paper is in `pipeline_modular/` (`python run_all.py --exemplo`). It is deterministic: rerunning it regenerates `resultados/corpus_sintetico/` byte for byte.

## Reproducing the Semantic Web checks

Two scripts in `scripts/` make the Semantic Web results checkable. Both need `pip install rdflib owlrl pyshacl`.

| Script | What it does | Output |
| --- | --- | --- |
| `scripts/injecao_falhas.py` | Injects the five faults of Table 3 (F1–F5), one at a time, into copies of the synthetic graph, and records whether SHACL, CQ03 and OWL 2 RL + disjointness detect each one | `resultados/corpus_sintetico/injecao_falhas.{json,csv}` |
| `scripts/web_semantica_corpus_real.py` | Takes the real-corpus graph built by the notebook, replaces the assertion texts, evidence excerpts and titles with `[texto omitido]`, and runs SHACL, OWL 2 RL and every competency query on it | `resultados/corpus_real/web_semantica/` (redacted graph, SHACL report, one CSV per query, `resumo.json`) |

```bash
python scripts/injecao_falhas.py
python scripts/web_semantica_corpus_real.py      # after running the notebook on the real corpus
```

> [!NOTE]
> The redacted real-corpus graph keeps every event, participant, grounding node, definition, IRI and URL; only the text literals are removed. Redaction does not change the validation or query results, and the script checks this for SHACL and CQ03.

## Repository Structure

```text
Bias_in_Violence_News/
├── experimento_noticias.ipynb     # step-by-step pipeline (collection → RDF → SPARQL/SHACL → networks)
├── schema_noticias.json           # JSON Schema (v1.1) of a collected news record
├── regras_grupo_sintetico.json    # sex-swap rules for the synthetic comparison group
├── urls.csv                       # real corpus URL list
├── requirements.txt
├── ontologia/
│   ├── bias_ontology_v0.5.ttl     # OWL ontology (60 classes, 52 properties, 49 individuals)
│   ├── shapes.ttl                 # SHACL shapes (closed-world validation)
│   ├── definicoes.csv             # 31 definitions (legal, academic, operational)
│   ├── referencias.csv            # 10 references (laws, papers, annotation guide)
│   └── marcadores.csv             # 9 linguistic markers (regular expressions)
├── dados/
│   ├── anotacao/                  # event and interpretation annotations (real corpus)
│   └── log_coleta.csv             # collection log
├── resultados/
│   ├── corpus_real/               # network, definitions, SHACL report, null control and web_semantica/ (redacted graph + query outputs)
│   └── corpus_sintetico/          # results of the synthetic validation run
├── scripts/                       # fault injection (Table 3) and real-corpus Semantic Web checks
├── pipeline_modular/              # script version of the pipeline (p01–p10, SPARQL queries)
├── artigo/                        # LaTeX source of the paper (SBC template) and figures
└── docs/                          # notebook guide and notes on the real-corpus update
```

## The Ontology at a Glance

The core idea is the **grounding pattern** (`bias:Fundamentacao`), an n-ary node attached to every judgement triple.

| Element | Role |
| --- | --- |
| `TextualAssertion`, `DescribedEvent`, `Participante` | The text, the event it reports and the people in it. Sex is the one **attributed by the text**, with its inference basis. |
| `FormaDeViolencia`, `TipoPenal`, `ViolenciaDescrita` | Forms of violence, criminal offences and descriptive phenomena, in disjoint hierarchies (e.g. femicide = Brazilian Penal Code art. 121-A, Law 14.994/2024). |
| `BiasMechanism`, `BiasInterpretation` | Five mechanisms (agency erasure, framing, essentialization, stereotypical association, overgeneralization); interpretations are n-ary, with status, confidence, evidence and author. |
| `Fundamentacao` | Subject, predicate and object of a judgement triple, **under which definition** it holds (`segundoDefinicao`), the evidence excerpt and the asserting agent (`prov:wasAttributedTo`). |
| `Definicao`, `Referencia` | Each definition has a type (legal, academic, operational), text (`⊑ skos:definition`), locator, verification status and source (`prov:wasDerivedFrom`). |

Verification has three complementary layers: **OWL 2 RL** reasoning with disjointness checks, **SHACL** shapes in the closed world, and **ten SPARQL competency questions** (CQ01–CQ10).

## Results

**Synthetic corpus (pipeline validation)**

| Check | Result |
| --- | --- |
| Injected faults detected (F1–F5) | 5 / 5; no single layer detects all (`injecao_falhas.json`) |
| SHACL conformance / triples without grounding (CQ03) | conforms / none |
| Modularity vs. degree-preserving null model (200 networks) | $Q = 0.459$ vs. $0.281 \pm 0.038$; $z = 4.69$; $p = 0.005$ |
| Planted asymmetries recovered | the large ones (agency erasure, pathologization, $q < 0.05$); not the 15 p.p. one |

**Real corpus (22 reports)**

| Check | Result |
| --- | --- |
| Grounded triples / SHACL | 200 / conforms (`web_semantica/resumo.json`, `shacl.txt`) |
| Definitions in use (CQ05) | 20 of 31 |
| Triples under two competing definitions (CQ04) | 6 (descriptive vs. Law 11.340, art. 7, I) |
| Triples relying on unverified definitions (CQ07) | 48 |
| Modularity vs. null model | $Q = 0.431$ vs. $0.369 \pm 0.041$; $z = 1.51$; $p = 0.080$ (inconclusive) |
| Synthetic comparison group (null control) | difference 0 on all 24 attributes; graph classification at or below chance |

## Conclusion Key Points

### Representation (RQ1)

- **Traceable judgements:** every judgement triple is linked to a definition, a source, an evidence excerpt and an agent.
- **Disagreement as data:** competing definitions and outlet divergences become queryable. The same case is reported as *homicídio* by one outlet and *feminicídio* by another, and the graph keeps both, each with its legal definition.
- **Complementary verification:** SHACL, SPARQL and OWL reasoning each caught a different class of error.

### Network Structure (RQ2)

- **Case type, not framing:** in the real corpus, communities follow the type of case (partner violence, child maltreatment, lethal cases), and agentless constructions accompany deaths. Crime type and outcome must be controlled before attributing any difference to the perpetrator's sex.

### Case Study (RQ3)

- **Still open:** the real corpus has only female perpetrators. The null control shows the pipeline is ready for the comparison, which requires real reports with male perpetrators.

### Future Work

- **Annotation:** human review of the candidate interpretations and a second annotator (Cohen's kappa).
- **Ontology:** concepts revealed by real use (attempted femicide, torture, vicarious violence), a versioned IRI, SKOS concept schemes and full DL reasoning.
- **Language models:** use the grounded graph to evaluate models with and without the definitions.

## 🏆 Acknowledgments

I thank Prof. Dr. Dilvan de Abreu Moreira (SCC0283) and Prof. Dr. Diêgo Raphael Amâncio (SCC5882) for the courses that shaped this work, and my advisor for suggesting that every triple should carry its definition — the idea at the centre of this representation.

## How to cite

```bibtex
@misc{Damas2026BiasViolenceNews,
  author       = {Damas, Ghivvago},
  title        = {Semantic-Structural Representation of Bias in Violence News},
  year         = {2026},
  howpublished = {Final project, SCC0283 and SCC5882, ICMC, Universidade de S{\~a}o Paulo},
  url          = {https://github.com/GhivvagoDamas/Bias_in_Violence_News}
}
```

## License

Code is released under the [MIT License](LICENSE). The ontology and its tables (`ontologia/`) are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
