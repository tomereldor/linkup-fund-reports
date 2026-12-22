# Evaluation method

Written 2026-12-21. Updated 22 Dec 2026, before the `eval-freeze` tag; every change made that day is listed in "Limits and changes before the freeze". Corrected after the run on 22 Dec 2026 for facts that did not happen as planned; every correction is listed in "Post-freeze disclosures, 22 Dec 2026". No rule, metric definition or registered comparison changed. Dataset design lives in `docs/DATASET.md`. Results live in `reports/`.

## Question we answer

**Which web search API should the fund put behind its internal assistant, and with which settings per query type?** Quality first, then latency, then cost.

## Two tracks

| | Track A: search layer | Track B: answer products |
|---|---|---|
| **What it isolates** | Retrieval quality only | What a user would see end to end |
| **Vendors** | Linkup `searchResults` (fast, standard, deep) · Perplexity Search API · Parallel Search · **Serper (fund's current baseline)** · **no-search arm** (LLM alone) | Linkup `sourcedAnswer` (standard, deep) · Perplexity answer API (Sonar Pro or its successor, see note) · **Claude + native web search**. The Parallel Task API arm planned here **did not run** |
| **Answer written by** | One fixed LLM + one fixed prompt for all vendors | Each vendor's own product |
| **Why it matters** | Matches the fund's set-up: their own LLM in an open-source chat UI calls a search tool | Answers the Head of Engineering's point that Linkup feels "comparable" to Claude native search |

- **No-search arm**: the same LLM answers with no tool. Any vendor that does not beat this arm on `slow` and `static` rows adds little on those rows.
- **Perplexity note**: Sonar Chat Completions ended on 2026-09-27 (Perplexity migration docs, per `HARNESS.md`). The `sonar-pro` arm calls Perplexity's Agent API with `effort=fast`, Perplexity's own mapping for Sonar Pro. **Disclosure:** in the smoke test of 2026-12-21 that preset ran the model `openai/gpt-6-luna`, **not a Sonar model** (`HARNESS.md`, VERIFY item 5). The arm measures Perplexity's current answer product, whatever model Perplexity routes it to.

## Pipeline

```
queries.jsonl ──► vendor adapters ──► raw cache (JSON per vendor × query)
                                          │
                     Track A: fixed LLM + prompt ──► answer
                     Track B: vendor answer as returned
                                          │
                     blind judge (vendor names stripped, order shuffled)
                                          │
                     scores.csv ──► metrics + bootstrap CIs ──► reports/
```

## Fairness rules

1. **Each vendor runs per its own docs' best practice.** Default arms use recommended defaults with no filters. Routed arms add filters from one vendor-neutral intent, the same for every vendor (`docs/PLAN.md`, "Routed arms").
2. **Same LLM, same prompt, same settings in Track A (default temperature).** Only the search results change.
3. **Equal context budget in Track A.** Top 10 results per vendor, each truncated to the same token cap, so a vendor does not win only by sending more text.
4. **Judge is blind.** Vendor names, URLs that reveal the vendor, and answer order are hidden or shuffled.
5. **Raw outputs are cached** before any LLM step. Re-scoring never re-calls a vendor, so every vendor is graded on the same snapshot.
6. **Same time window.** All vendors run within one 2-hour window per day, so `fast` rows see the same news.
7. **Prices are list prices** checked on the vendor's own pricing page on the run date, recorded in `config/pricing.json` with the date.
8. **Conflict of interest stated.** The evaluation is written by a Linkup engineer. Mitigations: the grading rule is set by what the question asks, not by vendor results, and every change to it is logged. **Disclosure:** `must_include` and 3 gold answers (credit-11, risk-13, tax-10) were revised on 2026-12-21 after a 10-query sample had been seen; the original rows are in `data/queries.judge-v1.jsonl`. `must_include` changed on 46 rows, 40 of them test rows; on the sample the change helped rivals more than Linkup. The fund may swap in its own queries, all raw outputs shared. **Second disclosure:** `must_include` was reworded on 8 rows on 22 Dec 2026, before the `eval-freeze` tag ("Limits and changes before the freeze").
9. **Same date line for every Track B vendor.** Each vendor, Linkup included, gets the line `Today is <run date>.` in front of the question. No vendor gets the date in a system prompt. Before 22 Dec 2026 only the Claude arm was told the date.

## Grading

- Judge reads: query, gold answer, `must_include`, `nice_to_include` and the candidate answer. It reports facts; code sets the grade.
- **SimpleQA-style grade plus one**: `correct` · `incomplete` · `incorrect` · `not_attempted`.
  - `correct`: every `must_include` fact present, nothing contradicts the gold. A fact is in `must_include` only if the question asks for it; sources are scored separately.
  - `incorrect`: a wrong fact stated as true, or a false premise accepted.
  - `incomplete`: nothing false, but a required fact is missing.
  - `not_attempted`: says it could not find or confirm the answer.
- **Failures of the harness are not grades.** Both kinds sit **outside every rate**, cost and paired comparison, and the report counts them per arm.
  - `judge_error`: the judge API call failed, or the judge's reply could not be parsed. Until 22 Dec 2026 an unparseable reply was graded `incorrect`.
  - `harness_error`: the router or the answerer failed, or the answerer returned an empty reply.
  - A failed **vendor** call is different: it is graded `error` and stays in the denominator of that vendor's rates.
- **Trap rows**: accepting a false premise or inventing numbers is `incorrect`. Saying "no public source" with a partial cited answer is `correct`.
- **Judge check**: one human (Tomer) blind-labels 25 items from dev rows, including no-search and planted wrong answers so the judge is tested on errors. Report **Cohen's kappa** judge vs human. Target **kappa ≥ 0.7**; below that, fix the judge prompt and re-score from cache, unless the disagreements trace to the human labels (the case on 22 Dec 2026, described in the bullets of this section). Measured on 22 Dec 2026 on answers from the **21 Dec 2026 dev run** (`runs/2026-12-21`), not on the 22 Dec 2026 run (25 items, 7 planted, `scripts/kappa_check.py`): kappa **0.53**, 95% bootstrap interval 0.27 to 0.78, raw agreement 18 of 25 (72%). **The 0.7 target was missed on four grades.** With incorrect and not_attempted merged: kappa 0.72, interval 0.45 to 0.93, agreement 21 of 25 (84%). Both kappa intervals (percentile bootstrap, 10,000 resamples of the 25 pairs, seed 20261222, computed from the confusion table printed by `scripts/kappa_check.py`). With 25 items the interval is wide, so raw agreement is reported beside kappa.
  - The 7 disagreements: 3 where the judge said not_attempted and Tomer's label "Bad" was mapped to incorrect (the label words did not separate the two; mapping in `docs/DECISIONS.md`); 3 where the judge said incorrect and Tomer said correct; 1 where the judge said incomplete and Tomer's "Bad" became incorrect.
  - Two of the three judge-incorrect, human-correct items are tax-10 answers that give the 2026 phase-down threshold as $500,500; the verified reference says $505,000. The third is a planted answer.
  - **Adjudication, 22 Dec 2026, not blind.** Tomer was shown the 5 disagreeing vendor and no-search answers with the judge's reason and sided with the judge on all 5 (tax-10 twice, credit-11, legal-08, risk-13; on legal-08 he noted the answer both declines and names an out-of-date holder). The 2 planted disagreements were not adjudicated. The judge prompt was therefore kept at `judge-v2`. The blind kappa of 0.53 is the one reported; 23 of 25 after adjudication is context, not a kappa.
  - Tomer wrote grades in his own words (Great, Good, Medium, Bad); one fixed mapping to the four grades was stated before any agreement number was computed.
- **Citation check** on **10 items** (cut from 25 on 22 Dec 2026): does the cited page actually support the claim? **Not run.** No citation support rate is reported.

## Metrics

| Metric | Definition |
|---|---|
| **Accuracy** | correct / all queries. "All" leaves out `judge_error` and `harness_error` rows and keeps vendor `error` rows; the same holds for false-claim rate and penalized score |
| **Precision when attempted** (the report's **correct-given-attempted**) | correct / (correct + incorrect). `incomplete` and `not_attempted` are in neither part |
| **False-claim rate** (lead measure) | incorrect / all queries. Missing facts count as `incomplete`, not here |
| **Penalized score** | (correct − incorrect) / all. Rewards saying "not found" over a wrong answer, which is what a fund wants |
| **Freshness** | The judge's yes/no call on whether the answer is current for the run date and the query's freshness class. Averaged over all rows, not `fast` rows only. The share of cited sources dated inside the query's window is **not built** |
| **Source quality** | **Authority-domain share**: share of cited URLs on a `gold_sources` domain or the authority list in `config/authority_domains.json` (regulators, courts, `.gov`, issuer IR sites, EDGAR). Only URLs the answer itself cites count, in both tracks; sources searched but not cited do not. An answer with no citations is reported as such |
| **Latency** | Client-side wall clock per call, same machine and region. Planned at concurrency 1; **no latency pass ran**, so every reported figure comes from the eval run at **concurrency 4**. Report **p50 and p95** per vendor and depth. Only the successful attempt is timed |
| **$ per query** | Search list price + LLM token cost (Track A) or vendor price (Track B) |
| **$ per correct answer** | Total $ / number of correct answers |

## Statistical limits

- **80 queries.** A single accuracy rate carries about **±10 points** (95% CI). The headline uses the 70 test rows, minus any without a reference answer or with a `draft` one: **67 scored test rows**, because tax-13, tax-15 and credit-06 are test rows left out of scoring.
- **Compare vendors paired**: same queries, per-query difference. Paired tests cut noise because hard queries are hard for everyone.
  - **Paired bootstrap** (10,000 resamples of queries) for the CI on each accuracy difference.
  - **McNemar test** on correct/not-correct pairs as a check.
- **Smallest gap we can reliably detect**: about **20 points** between two vendors on 70 rows; a 10-point gap would usually be missed. Anything not significant is reported as "no clear difference".
- **Three primary comparisons**, named before the run: `linkup-standard` vs `perplexity-search`, `parallel-basic` and `serper`, Holm-corrected. Every other comparison is exploratory.
- **Secondary test family**, registered on 22 Dec 2026 before the `eval-freeze` tag: **false-claim rate** on the same 3 pairs (`linkup-standard` vs `perplexity-search`, `parallel-basic` and `serper`), Holm-adjusted over a fixed family of 3.
- **A missing comparison counts as p = 1** in both families, so dropping an arm never makes the other tests easier to pass.
- **Segments** (team, query type) have 15 or fewer rows each: **directional only**, no claims of significance.
- **Run-to-run variance** is not measured: no repeat runs (cut for scope, confirmed on 22 Dec 2026). One run per vendor and query; stated as a limit.

## Threats to validity

| Threat | Effect | Mitigation |
|---|---|---|
| Author acts for Linkup | Query choice may favour Linkup | Rules changed after a 10-query sample, disclosed in fairness rule 8; fund swaps in real queries; all raw data shared |
| Gold written from memory | Wrong gold marks a right answer wrong | No `draft` gold ships; every row verified against `gold_sources` |
| `fast` gold drifts | Vendors judged on different truths | Run-day golds researched from primary sources and refereed on 22 Dec 2026 **before any vendor is fetched**; proof is the commit order (`eval-freeze` tag, gold-only commit, fetch); all vendors in one window |
| Reference answers researched with Claude's web search; Claude also answers and grades. `claude-sonnet-5-5` writes the Track A answers, `claude-opus-5-5` grades, and the Claude web search arm runs on `claude-sonnet-5-5`: **one maker, Anthropic, for answerer, judge and a contestant** (decision D6 in `docs/DECISIONS.md`) | May favour the Claude arm | Primary-source URL behind each answer; blind judge; human labels; disclosed. No judge from a second lab |
| LLM judge prefers long answers | Inflates verbose vendors | Grade on `must_include` facts, not style; kappa check |
| LLM answers from memory | Search quality hidden on old facts | No-search arm; read results on `fast` rows separately |
| Queries not from fund staff | Mix of query types may not match real use | Weight by the fund's real mix from Serper logs (next section) |
| US-centric, English only | Says little about EU or non-English sources | Stated as out of scope |
| Vendor-side caching or rate limits | Latency looks better or worse than production | Cold and warm runs logged. Retry time is **not** in the latency figures (limit) |

## Limits and changes before the freeze

Everything in this section was decided on 22 Dec 2026, before the `eval-freeze` tag. The log is `docs/DECISIONS.md`.

### Run-day golds before the fetch

- **28 time-sensitive rows** (`verify_at_run`) need a reference answer that is true on the run day.
- **Researched before any vendor was fetched.** On 22 Dec 2026 researchers answered the 28 rows from primary sources, working from an export without the 21 Dec 2026 answers (`data/run-day/steps-<team>.jsonl`). A referee then ruled on each row: 22 accepted, 5 fixed, 1 left out (`data/run-day/REFEREE.md`, final text in `data/run-day/golds-final.jsonl`).
- **27 rows have a run-day gold.** credit-06 is **left out as unresolved**: "none found" could not be confirmed.
- **tax-13 and tax-15 are left out** of scoring: their golds are still `draft`.
- **Order of proof:** the `eval-freeze` tag, then **one gold-only commit**, then the vendor fetch. The commit times show the golds came first.
- **Six golds are re-checked just before the fetch**, because the first check ran at about 14:24-14:33 Paris, before the US working day: risk-04, legal-04, legal-05, tech-04, tech-06, credit-04.
- **Limits of the gold check:**
  - Some `run_day_check` texts in the researchers' export hint at the 21 Dec 2026 answer.
  - On the rows marked "consistency read only" in `data/run-day/REFEREE.md`, the referee compared the text with the cited evidence and did not reopen the pages.
  - Golds of the form "none found" (for example legal-05) cannot be fully proven.

### `must_include` reworded on 8 rows

- **Rows:** tech-04, tech-05, legal-04, credit-04, risk-06, credit-08, credit-05, tax-05. legal-04 is a dev row; the other 7 are test rows.
- **Timing:** written **after the run-day golds were researched and before any vendor answer for 22 Dec 2026 existed**. Tomer approved all 8.
- **What changed:** "or none found" was removed where items do exist, and wordings that made one of several defensible answers the only right one were widened. No `gold_answer` changed in that step.
- **Five of the 8 name run-day facts**, so they sit in the freeze commit, not in the gold-only commit.
- **Details and undo:** `data/VERIFICATION.md`, section "`must_include` rewording, 22 Dec 2026". Earlier file: `data/gold-check/queries.before-must-include-2026-12-22.jsonl`.

### Cut under the same-day deadline

The deadline moved to the evening of 22 Dec 2026. Each cut is a limit on what the results can claim.

| Cut | What the reader loses |
|---|---|
| **No repeat runs** | Run-to-run variance is unknown; a small gap may be luck |
| **No second judge** | Every grade comes from one model, `claude-opus-5-5`, which shares a maker with the Claude arm |
| **One human labeller** (Tomer, 25 answers) | No check of the human labels against a second person; kappa rests on 25 items |
| **Cache fingerprints not extended** | The cache does not detect every changed input. Mitigation: a new run date, and no query or prompt edits after the tag |
| **Retry latency not timed** | Only the successful attempt is timed, so p95 understates vendors that needed retries |
| **Latency pass not run** | Latency comes from the eval run at concurrency 4, not from single calls; the headline latency covers the 67 test rows |
| **Freshness share not built** | No share of cited sources dated inside the query's window; freshness is the judge's yes/no call over all rows |
| **Citation support check** cut to 10 items, then **not run** | No measure of whether cited pages support the claims |
| **Router `router-v1` frozen untuned** | Routed arms may underperform what tuned settings would give |
| **Parallel's filters and the routed arms first used live in the full run** | These request shapes were documented but not sent live before the freeze (`HARNESS.md`, VERIFY items 3, 11, 12), so a fault would first show in the scored run |
| **No full-page re-check of the 10 snippet-only golds** | Weaker evidence on 10 rows |

## Post-freeze disclosures, 22 Dec 2026

Written after the run of 22 Dec 2026. Each line corrects a statement of fact in this file; no rule, metric definition or registered comparison changed. Source: `reports/ANALYSIS.md`.

| Planned in this file | What happened |
|---|---|
| Latency measured at concurrency 1 in a separate pass | **No latency pass ran** (`runs/2026-12-22/latency/` is absent). Every latency figure is from the eval run at **concurrency 4** (`runs/2026-12-22/run_meta.json`). Treat latency ranks as rough |
| Parallel Task API arm in Track B | **Did not run** (decision D8 in `docs/DECISIONS.md`). Track B has 4 arms: `linkup-answer-standard`, `linkup-answer-deep`, `sonar-pro`, `claude-websearch` |
| Citation support check on 10 items | **Not run.** No citation support rate exists |
| Judge-vs-human kappa | Measured on 25 answers from the **21 Dec 2026 dev run**, not on the 22 Dec 2026 run. `reports/results.html` finds no overlap between `labels/human.csv` and the 22 Dec 2026 records, so judge quality on the scored run is **unmeasured** |
| Headline on "at most 67" test rows | **67 scored test rows** per arm, 14 arms; 77 scored rows with the 10 dev rows. Left out: credit-06, tax-13, tax-15 |
| Prices checked on each vendor's pricing page on the run date (fairness rule 7) | Linkup, Perplexity Search and Anthropic entries were confirmed on 21 Dec 2026. **Parallel and Serper entries still carry `verify=true`** in `config/pricing.json`, and the Perplexity fast-search price used by `perplexity-routed` |

- **Errors:** 0 errors in the final records (1,120 rows), after one judge retry (linkup-answer-deep on credit-11, a dev row).
- **One reference answer was amended after the freeze: credit-01** (Carvana total debt, a test row).
  - **What changed:** one sentence was added saying the 10-Q balance-sheet lines ($4,874 million, $283 million) include finance leases and do not conflict with Note 9. No figure was changed.
  - **Reason:** the judge graded answers quoting those lines as wrong for three arms and right for two.
  - **Evidence:** the run-day referee's note in `data/run-day/REFEREE.md`, written before the freeze. The filing was not re-opened after the run.
  - **Re-grade:** credit-01 was re-judged on all 14 arms on 22 Dec 2026 with `judge-v2` unchanged. No other row was re-judged.
  - **Effect:** `linkup-standard`, `parallel-basic` and `perplexity-search` each gain 1 correct answer (58, 62 and 60 of 67); `perplexity-routed` moves from not_attempted to incomplete.
  - **Records:** grades before the re-grade are kept in `runs/2026-12-22/pre-regrade-credit-01/`; the amendment is logged in `data/VERIFICATION.md`.
  - **Outside the stated exception.** The run rule allows a post-freeze change only for a reference answer proven wrong by a primary source. The credit-01 reference was not wrong; a clarifying sentence was added, and the filing was not re-opened after the run. Read the result both ways: before the re-grade `linkup-standard`, `parallel-basic` and `perplexity-search` had 57, 61 and 59 of 67 correct and the gap to Serper was +28 points (+18 to +39); after it, 58, 62 and 60 and +30 points (+19 to +40). No registered comparison changes its reading.
  - **Unresolved detail.** The reference gives a Note 9 current portion of $302 million (excluding finance leases) and a balance-sheet current portion of $283 million (said to include them). The smaller figure including more is odd and was not checked against the filing.
  - **Spend:** $0.19 of Anthropic judge calls for the re-grade; total spend for the run $44.13.
- **Track B instructions were not identical.** The Perplexity and Claude answer arms were sent "Be concise and factual, and say plainly when you cannot find the answer." Linkup `sourcedAnswer` takes no instruction field in the harness, so it got only the date line and the question. Linkup `sourcedAnswer` standard still declined more often (6 of 67).

## With the fund's Serper query logs

1. **Sample** 300 queries from the last 90 days, stratified by team. Strip names, deal names and tickers the fund flags as sensitive, on the fund's side.
2. **Label** each with `query_type` and `freshness`. Measure the **real mix** (for example, if 40% are `fresh_news`).
3. **Re-weight** our 80-query results by the real mix to estimate the fund's own accuracy.
4. **Held-out set**: 20 real queries, gold written by fund staff, never seen by the vendor tuning the routing.
5. **Replay** the held-out set through all vendors. Routing settings are frozen before the replay.
6. **Volume** from the logs feeds the ROI model (searches per user per day, peak concurrency for latency planning).
