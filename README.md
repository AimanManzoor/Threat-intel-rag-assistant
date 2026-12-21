# Threat-Intel RAG Assistant 🛡️

Retrieval-Augmented Generation prototype over Unit 42 threat intelligence reports. Built with LangGraph, Anthropic Claude and Cohere, with source-excerpt inspection, citation-ID checks and bounded answer-check retries. Factual support and answer quality require separate evaluation.

**Read the [architecture document](docs/architecture.md)** for design rationale, the StateGraph diagram, measured eval results, and the v0.2 roadmap.

## Compare evidence before relying on a claim

Open **Evidence reliability** in Streamlit. The fictional reports start with
opposing analyst labels. Change the second scope to Q2 or enter an old publication
date to see why a comparison needs review. The default 90-day window is adjustable.
Matching scope uses trimmed, case-insensitive text. Agreement cannot establish truth.
This standalone exercise uses manual labels and makes no provider calls. The JSON
download contains entered excerpts. Use only non-sensitive examples.

## Check REA evidence before review

Run `python -m streamlit run app.py` and choose **REA evidence check**.
Compare **Filtered page** with **Interrupted**. The first contains two valid
rows from a larger selection. The second lacks a final metadata record.
Inspect the counts, choose an analyst disposition when available and download
the receipt. Dispositions record local decisions only.

For a [REA JSONL object collection](https://github.com/morluto/rea/blob/main/docs/getting-started/cli.md),
use **Upload JSONL** on a private server or run
`python src/rea_receipt.py observations.jsonl` locally. Append
`--exit-code 0` only if you verified the export command succeeded.
The 2 MiB consumer checks terminal metadata and counts. Exit codes are
0 for matching framing, 2 for review and 1 for blocked input.
Bare arrays lack the required trailer. SHA-256 identifies the bytes
checked. Source authenticity and claim support need separate review.
The checker sends no data to an LLM or retrieval index.

## Monitor routing and measure human review

In Streamlit, select **Review routing → Backup review → Run routing** with
paid ranking off. Switch to **Routing monitor** in the same session. Inspect
the excerpts and compare the original shortlist against your judgment.
Accept it, correct up to three IDs, or escalate for another review.
Escalation records a decision locally. The dashboard sends no notifications.

The monitor shows route counts, median router latency, abstentions and
provider failures. A flat price you enter models potential API savings
against one provider attempt per run. Use actual billing data for cost claims.
The review metric averages the change in Precision@3 against synthetic labels
for accepted and corrected outcome runs. Review coverage matters because
the reviewer chooses which runs to inspect. Phrase searches and escalations
are excluded from that change.

### Does a correction make evidence easier to find?

After saving a review, inspect **What changed in this shortlist?** for
relevant IDs gained and lost. The session summary counts shortlists with
more, fewer or the same number of relevant excerpts. Mean reciprocal rank
at 3 (MRR@3) tracks how early the first relevant result appears.

For example, in the synthetic Backup review, changing `[2, 5, 1]` to
`[1, 5, 2]` keeps Precision@3 at 1/3 but raises reciprocal rank from
1/3 to 1. Moving useful evidence earlier can help a reviewer who reads
only the first result. This exercise does not measure reading time or
factual accuracy. Inspect lost IDs even when the average improves.

The JSON report includes per-run impact. Pending reviews, escalations and
phrase searches have null impact and do not enter either average.
Download the JSON report before reloading. The last 100 runs belong to the
current session. The monitor keeps original and revised IDs separately and
omits search text, excerpts and credentials. These exercises use synthetic
cases and do not track the main Threat Q&A workflow.

## Try the review router

Run `python -m streamlit run app.py` and select **Review routing**.
Choose **Find a phrase** to see literal matches, or **Find completed reviews**
to rank the six synthetic excerpts. Compare Access review with Backup review,
inspect the scores and download the decision. This exercise is separate from
the main Threat Q&A workflow.

The local Naive Bayes model shortlists up to three excerpts. A score below
0.5 log odds or a tie across the cutoff triggers review. This threshold is
an experimental heuristic. With no positive scores the router abstains.
Offline or after a provider failure, it retains only qualifying local results
and excludes unresolved cutoff ties. An explicit model abstention stays empty.

For private testing, set THREAT_ENABLE_REVIEW_ROUTER=true, ANTHROPIC_MODEL
and ANTHROPIC_API_KEY in the server environment. Check the paid option before
running a case to permit one generation attempt on uncertain results.
Only synthetic excerpts and their IDs go to the provider with the review
rubric. The limit applies per click. Repeated clicks can incur additional charges.

## Benchmark review quality and cost

In **Ranking comparison → Test three new review cases**, select **Run offline benchmark**.
Compare keyword and Naive Bayes rankings across access, backup and training
reviews, then download JSON. The benchmark always evaluates the first three
positions in a fixed candidate order. The slider controls the separate order
experiment below.

Run `python -m eval.review_benchmark` offline. The [three synthetic cases](eval/review_benchmark.py)
use 18 excerpts separate from the training sentences. The keyword rule
retrieved 4 of 9 relevant excerpts and Naive Bayes retrieved 9 of 9.
These examples are small and hand-authored. Real analyst performance and
live LLM quality remain unmeasured.

For a private paid comparison, set ANTHROPIC_API_KEY and ANTHROPIC_MODEL
in your shell. Set INPUT_RATE and OUTPUT_RATE to your model's USD prices
per million tokens, then run:

```bash
python -m eval.review_benchmark --live --input-per-million "$INPUT_RATE" --output-per-million "$OUTPUT_RATE"
```

This sends only the synthetic candidate IDs and texts with the rubric for
up to three generation attempts. Each method sees the same candidate order.
Empty slots count as misses. Check status alongside precision and reciprocal
rank. Failed and invalid responses stay in the output and cause a nonzero
exit. Unknown costs appear as null. Estimates cover token charges only.
Single-run timings include local model fitting or remote request time and
exclude client setup.

## Try the ranking comparison

Run `python -m streamlit run app.py` and choose **Ranking comparison**.
Choose **Original exercise** or **Ambiguous wording** and move **Reports
reviewed** from one to six. Compare input order, a keyword rule and an
offline multinomial Naive Bayes reranker. Select a method to see its
change from input order and inspect which excerpts moved up or down. Inspect
the relevance labels, then download the results as JSON. For a terminal
summary at depth three, run `python -m eval.ranking_comparison`.

The [reranker](eval/review_ranker.py) uses eight synthetic outcome sentences
and eight other sentences with add-one smoothing and equal class priors.
Higher log odds rank first. Unknown words contribute zero and ties preserve
input order. The keyword rule was designed on the original exercise.
Each exercise reuses six excerpts in 720 orders. These examples demonstrate
ranking behavior. Measuring analyst benefit requires independent reports
and timed reviews.

## Offline evidence graph dashboard

Select **Evidence graph (offline)** in the Streamlit app to explore report-to-CVE
mentions, inspect source lines and download a bounded investigation receipt.

- Built using Graphify's actual build/export APIs.
- Five processed reports, three CVEs and three mention edges in the current snapshot.
- Python harness enforces an allowed tool, exact plan fields, source verification,
  at most two navigation hops and 20 returned edges.
- Graph lookup runs offline. Optional private briefing ranking requires separate opt-in.
- Known related-article footer sections are excluded to reduce misleading links.

Run: `python -m streamlit run app.py --server.address 127.0.0.1`.

The graph records literal mentions, not exploitation relationships or proof of
factual correctness. This is an agent-tool harness foundation; a graph-enabled
LLM planner and multi-hop RAG answer generation are not implemented.

See [scope, verification, Graphify rebuild and research limits](docs/evidence_graph.md).

## Ask for CVE source reports

In **Evidence graph (offline)**, use **Find source reports** with a question such
as **Which reports mention CVE-2025-20333?** The deterministic adapter validates
the request, submits a fixed one-hop plan to the harness and returns source-file,
line and excerpt evidence.

Unknown identifiers produce a scoped no-match response. Multiple CVEs, broader
threat questions and extra instructions ask for clarification without tool calls.
This is a narrow source-lookup baseline, not an LLM planner or general NLP system.

CLI: `python -m src.evidence_question --question "Which reports mention CVE-2025-20333?"`

Reference checks: `python -m eval.evaluate_graph_questions`.

Validation: **82 regression tests and 15 controlled source-lookup reference cases**.
No model accuracy or general language-understanding score is claimed.
See [question contract, evaluation and limits](docs/evidence_questions.md).

## Evidence Quality Scorecard

In **Evidence graph (offline)**, expand **Evidence Quality Scorecard** and run
the checks. A versioned, human-labeled fixture contrasts locating a mention,
withholding a broader conclusion, and finding no match in the approved corpus.
The scorecard shows expected and observed statuses, the returned source lines
and excerpts, and tool and provider counts. Download the results as JSON.

The evaluator checks the exact excerpt fingerprint, source location, route,
and zero-provider budget. It tests the existing offline lookup contract.
Broader factual and claim-support judgments require independent human review.
See ECC's [eval harness](https://github.com/affaan-m/ECC/tree/main/skills/eval-harness)
for the reference-case and regression-gate pattern adapted here.

```bash
python -m eval.evaluate_evidence_quality
```

## Try the evidence ranking lab

Open **Evidence graph (offline) → Evidence ranking lab**. Read six synthetic
excerpts and choose up to three in priority order. Compare your choices
with the first three reports and download the result. An excerpt qualifies
when it describes a completed review and gives the outcome.

Precision@3 counts relevant selections divided by three, including empty
slots as misses. First relevant rank shows how many excerpts a reviewer
would read before reaching the first useful result. It measures position,
not elapsed time. Run `python -m eval.briefing_benchmark` to replay a
better selection, a regression and an abstention through the dashboard's
selection validator. These fixed examples measure scoring behavior only.
No model or external service participates.

## Explain this result

After a successful CVE source lookup in **Evidence graph (offline)**, open
**Explain this result** for a description of what the lookup established.
In a private run, enable optional LLM-assisted ranking with the environment
variables `THREAT_ENABLE_LLM_BRIEFING=true`, `ANTHROPIC_MODEL` (a model ID
available in your account), and `ANTHROPIC_API_KEY`. Keep the flag unset on
the public demo. Clicking **Rank excerpts with LLM** sends the CVE ID and
up to eight verified excerpts for one generation attempt, with SDK retries
disabled. The result displays up to three original excerpts with source
locations and offers a downloadable JSON receipt. Ranking needs at least
two candidate reports. Each CVE in the current approved graph has one
source report, so the bundled data demonstrates the offline explanation.
The ranking path is exercised with multi-source fixtures.

The model returns only ordered source IDs. The server validates those IDs
against the excerpts passed to the model, and the original lookup stays
available after abstention, invalid output, or a provider error. The
receipt records the evidence artifact fingerprint, model ID, source
selection, coverage, and attempted calls. Analysts still decide whether
the selected evidence supports their conclusions.

[Prompt Injection CTF's defender mode](https://github.com/AimanManzoor/prompt-injection-ctf)
informed the strict response boundary. [ECC's eval harness](https://github.com/affaan-m/ECC/tree/main/skills/eval-harness)
informed the regression checks for legitimate selections and invalid outputs.
Run `python -m unittest tests.test_evidence_briefing -v` to exercise these
cases without provider calls. For a private pilot, compare the ranked
briefing to the original ordering using analyst-labeled **Precision@3**
and time to locate supporting evidence. There are no measured ranking
quality or analyst time savings yet.

## Budgeted assistant (opt-in)

A fixed request controller routes exact-CVE source lookups to the existing
zero-provider graph path. Optional paid RAG permits one embedding, one rerank and
one generation operation, with SDK retries disabled, at most four source excerpts,
8000 serialized context characters and 1024 output tokens.

Unknown sources and excerpts outside approved report bodies are rejected. A model
response must use allowed source IDs and supporting quotes matched to the supplied
context after whitespace normalization; incomplete/invalid responses are withheld without automatic regeneration.
Quote membership does not establish claim support: generated candidates always
require human review.

Select **Budgeted assistant (opt-in)** in the app. Paid RAG is server-disabled by default: the owner must enable
`THREAT_ENABLE_PAID_RAG` for a controlled private test. A request also requires the
paid checkbox, existing provider credentials and an available model ID.
This flag does not govern the legacy Threat Q&A workspace.
No live accuracy improvement or billing savings have been measured.

See [request policy, setup, tests and limits](docs/budgeted_assistant.md).
Current offline coverage: **82 regression tests and 15 source-question reference cases**.

## Highlights (v0.1)

- LangGraph workflow with deterministic simple retrieval and bounded answer-check retries
- Sitemap-driven scraper for Unit 42 (robots.txt-respecting, polite rate-limiting, raw HTML + processed markdown separation)
- Dual-collection ablation infrastructure (vanilla + contextual Chroma indices)
- Cohere `embed-english-v3.0` + `rerank-english-v3.0` for retrieval and reranking
- 10-question domain-specific evaluation harness with measured metrics
- Initial evaluation and evidence-recording workflow; factual correctness, citation validation and rate-limit handling remain under improvement

## Planned v0.2 extensions

- Multi-agent architecture (supervisor + researcher + synthesizer + verifier) using LangGraph's supervisor pattern
- Potential Anthropic prompt caching for contextual retrieval (cost savings not measured in this project)
- Expansion to full 50-document corpus
- Hybrid BM25 + dense retrieval for CVE/IoC exact-match queries

## Tech stack

Python · LangGraph · LangChain · Anthropic Claude (Haiku 4.5 + Sonnet 4.5) · Cohere · Chroma · BeautifulSoup · markdownify

## Quick start

### Streamlit interface

The repository includes `app.py`, a Threat Intel interface for the current graph.
It replaces the locally copied Helios Solar labels, links, examples, and unsupported
accuracy caption. It displays model self-scores separately from measured accuracy,
retains results across UI reruns, exposes the full retrieved excerpts, and flags
citation IDs that do not exactly match those excerpts' source IDs.

After installing dependencies and configuring local API keys:

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

The app reuses a nonempty local `contextual` collection. If no usable index exists,
it waits for an explicit **Initialize search index** click before making Cohere
embedding calls. This hosted bootstrap embeds plain excerpts from `data/processed/`
without LLM context generation. Cloud storage resets can require initialization
again. Initialization and questions use the configured provider APIs.

See [Streamlit deployment](docs/streamlit_deployment.md) for setup, secret handling,
index lifecycle, validation limits, and the hosted verification checklist.

### CLI setup

```bash
git clone https://github.com/AimanManzoor/Threat-intel-rag-assistant.git
cd Threat-intel-rag-assistant
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # fill in ANTHROPIC_API_KEY and COHERE_API_KEY

python -m src.scrape_unit42         # scrape from Unit 42 sitemap
python -m src.build_vanilla_chunks  # chunk and cache
python src/build_index.py           # build Chroma indices
python -m src.graph "your question" # run a query
python -m eval.run_eval             # full evaluation
```

## Repo structure
src/
├── scrape_unit42.py    # Sitemap-driven scraper
├── contextual.py        # Chunking + (optional) LLM context generation
├── build_vanilla_chunks.py
├── build_index.py       # Dual Chroma collection builder
├── state.py             # RAGState TypedDict schema
├── nodes.py             # Six graph nodes (rewrite, route, retrieve, rerank, generate, self_check)
└── graph.py             # LangGraph StateGraph wiring
eval/
├── questions.jsonl      # 10 labeled questions
├── run_eval.py          # Evaluation runner
└── summary.md           # Latest metrics
docs/
└── architecture.md      # Design rationale + measured results + v0.2 roadmap
data/
├─ raw/                 # Scraped HTML (gitignored, regenerable)
└── processed/           # Cleaned markdown corpus
## Sister project

This is a domain transfer of [Advanced_Rag_LangGraph](https://github.com/AimanManzoor/Advanced_Rag_LangGraph), which is the v1 self-correcting RAG on a synthetic corpus. Same architecture, different data layer — demonstrating that the pipeline code is corpus-agnostic.

## License

MIT


## Routing correction and offline checks

The current route selects `simple` without a router LLM call.
The multi-hop node is a reserved stub and is not selected by this baseline.
Answer checking still permits two total attempts; reaching that cap does not guarantee correctness.

Run offline checks: `python -m unittest discover -s tests -v`.
These use the actual graph wiring and route function with controlled external nodes.
They verify routing, retry bounds and recorder checkpointing without API calls.

`eval/run_verified.py` records fresh answers and their generation-context chunks.
Its generated `eval/verification_*.json` reports remain local.
The committed evaluation summary is a historical baseline: generic keyword matches are not factual-accuracy measurements.
Exact citation-ID validation is implemented. Corpus cleanup, rate-limit backoff and stronger factual-answer evaluation remain pending.



## Exact citation-ID validation

The graph runs a deterministic citation check after the final model self-check.
It extracts bracketed IDs from the answer and compares them with exact source
IDs from the reranked excerpts supplied to generation. It also checks consistency
with the reported citation list. This adds no provider calls or retries.

The result includes citation_validation with status, parsed citations,
invalid IDs, and allowed source IDs.

Statuses:
- matched_ids
- invalid_ids
- inconsistent
- missing_citations
- no_sources

Case and whitespace are not silently repaired.

The Streamlit interface displays answers with citation problems as candidates
requiring review. The original text remains available in an expander.
CLI/API results preserve the candidate and include the validation report;
callers must inspect that report before using an answer.

Matching IDs establishes reference membership only. It does not establish
factual correctness, claim support, retrieval relevance, or correct abstention.
An uncited refusal can require review too; this check does not interpret refusals.

The offline suite now contains 82 tests, including the evidence-graph harness and dashboard. Checks cover unknown and missing IDs,
case and whitespace, full identifiers, inconsistent citation lists, and a high
model self-score that still fails citation validation.

Verification recordings retain the validation report and a fingerprint of
the checker source. Historical evaluation files are unchanged.
These tests do not establish a factual-accuracy score.

Run checks:
    python -m unittest discover -s tests -v


## Analyst evidence briefs

Successful graph source lookups can be downloaded as readable plain-text
briefs with source references, excerpts, scope limits and review prompts.
No additional provider or retrieval calls are made.

See [brief format and limitations](docs/analyst_brief.md).


## Corpus-quality dashboard

Select Corpus quality (offline) to inspect index-eligible files, declared metadata,
source fingerprints, duplicate-body candidates and footer-only CVE occurrences.
The audit is read-only and does not establish index readiness or factual accuracy.

See [audit scope and limitations](docs/corpus_quality.md).

## Interactive HTML evidence explorer

Explore public report-to-CVE mention connections through an interactive map.
Select a CVE to highlight its connections and inspect matching report excerpts,
source files and line references.

The dashboard uses a saved, verified evidence snapshot and makes zero AI calls.
Connections represent literal mentions, not proof of exploitation or severity.

### Run locally

From the repository root:

```bash
python3 -m dashboard.export_data
python3 -m http.server 8000 --bind 127.0.0.1 --directory dashboard
```

Open http://127.0.0.1:8000 in your browser.
Press Control+C to stop the server.

Public hosting is the next milestone; this local address works only on your computer.

## Dashboard evidence freshness

The dashboard exporter verifies the graph against its approved source reports.
GitHub Actions also checks that the committed dashboard snapshot matches the
verified export. Missing, stale or edited snapshot data fails the check.

Check without changing files:
`python -m dashboard.export_data --check`

Rebuild after reviewing source changes:
`python -m dashboard.export_data`

If source hashes no longer match the graph, review and rebuild the evidence
graph first. A snapshot match establishes consistency with the scoped corpus,
not factual accuracy, current threat status or source authenticity.
