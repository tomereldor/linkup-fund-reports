# Product feedback for Linkup engineering

One judge (`claude-opus-5-5`) graded 67 test questions on 22 December 2026. These notes use the [analysis](../03-tomer-work/reports/ANALYSIS.md) and saved records. Tomer reviewed most scored cases. The engineering brief also examines four raw responses for [tech-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#tech-04). The causes below remain hypotheses.

S1 could block the deal. S2 affects a type of question. S3 makes the product harder to use.

| # | Issue | Severity | Evidence (test rows) |
|---|---|---|---|
| FB-01 | Recent items are missed | **S1** | 16 of 25 on fast-changing rows vs 42 of 42 on the rest |
| FB-02 | `sourcedAnswer` standard declines too often | S2 | 6 of 67 declined vs 1 of 67 with the same search depth and a fixed answerer |
| FB-03 | Router accuracy fell on filtered questions | S2 | 10 rows lost, 0 gained on 30 domain-filtered rows (29 with one domain, [risk-14](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-14) with two) |
| FB-04 | Standard cited fewer approved or reference sites | S2 | 22% authority share vs 47% and 48% |
| FB-05 | Deep search took longer without a clear accuracy gain | S3 | 57 vs 58 of 67 at 3x the cost; answer deep 20.1 s p50 |

FB-01 to FB-05 are cuts made after the run; only 3 accuracy and 3 false-claim comparisons were registered.

### FB-01: Recent items are missed
- **Area:** quality, freshness. **Setting:** `searchResults`, `standard`, no filters.
- **Actual:** linkup-standard got 16 of 25 on rows whose answer changes within weeks. Parallel basic got 23 of 25, Perplexity Search 19 of 25, Claude native search 21 of 25. On fresh_news rows (n=12): Linkup 7, Parallel 12, Perplexity 10.
- **Rows:** all 8 rows Linkup lost to a rival are fast-changing. On 3 rows the newest source predates the reference event ([tax-05](https://tomereldor.github.io/linkup-fund-reports/answers.html#tax-05) and [credit-15](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-15) by weeks to months, [tech-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#tech-04) by about a week); on [credit-08](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-08) the missed facts are older than its newest source, so staleness does not explain that miss. Each call returned 10 results.
- **Depth does not fix it:** `fast` 16 of 25, `deep` 16 of 25, answer deep 20 of 25.
- **Customer impact:** credit is Linkup's weakest team in Track A: linkup-standard got 9 of 13 credit rows, Parallel basic 13 of 13.
- **Status:** post hoc cut, not a registered test (exact McNemar on the 25 rows about 0.04, unadjusted). Worth a targeted test.
- **Suggested fix (guess):** recency weighting when the query says "latest", "this week" or names an ongoing case.

### FB-02: `sourcedAnswer` at standard depth declines too often
- **Area:** quality, answer product. **Setting:** `sourcedAnswer`, `standard`.
- **Actual:** 52 of 67 correct (78%), 6 declined. Behind Claude native search (-12 points, interval -22 to -3) and `sourcedAnswer` deep (-12 points, -21 to -3); both exploratory.
- **Rows:** [credit-01](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-01), [credit-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-04), [credit-08](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-08), [legal-05](https://tomereldor.github.io/linkup-fund-reports/answers.html#legal-05), [risk-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-04), [risk-15](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-15). On [credit-01](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-01), [credit-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-04), [legal-05](https://tomereldor.github.io/linkup-fund-reports/answers.html#legal-05) and [risk-15](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-15) a fixed answerer with Linkup's standard `searchResults` was graded correct.
- **Wording:** on [legal-05](https://tomereldor.github.io/linkup-fund-reports/answers.html#legal-05) and [risk-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-04) the reference is "none found". "I can't confirm from the information provided" is graded as declined, because the grading rule needs a clear statement that none exist.
- **Shape:** median answer 450 characters with 2 sources, against 1,063 characters and 7 sources from the fixed answerer.
- **Not separated:** whether the answer step declined or the two API calls retrieved different pages.
- **Suggested fix (guess):** when results are thin, state what was found and its date, and say "none found in the window" when that is the finding.

### FB-03: The router missed ten answers on filtered questions
- **Area:** API, filtering. **Setting:** `includeDomains` with one domain (two on [risk-14](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-14)), set by an LLM router.
- **Actual:** on the 30 test rows with a domain set, linkup-routed got 17 right and linkup-standard 27: 10 lost, 0 gained, 8 declined. On the 37 rows with no domain set: 33 vs 31.
- **Not a wrong-site problem:** on all 30 rows the chosen domain is in that row's `gold_sources`.
- **Not Linkup only:** Perplexity lost 7 and gained 0, Parallel lost 6 and gained 0 on the same 30 rows.
- **Rows:** [risk-03](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-03) (fatf-gafi.org), [tech-02](https://tomereldor.github.io/linkup-fund-reports/answers.html#tech-02) (aicpa-cima.com), [tech-06](https://tomereldor.github.io/linkup-fund-reports/answers.html#tech-06) (github.com), [credit-01](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-01), [risk-05](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-05) and [risk-15](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-15) (sec.gov) all turned into declines. [risk-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-04) with a 7-day window plus treasury.gov returned 0 results.
- Across all answers with citations, the mean share of links to approved or reference domains rose from 22% to 49% with routing.
- **Next test:** Hold dates and depth fixed. Compare a strict domain filter with a preference for the same sites. The router changed several settings at once.
- **Suggested fix (untested):** a "prefer these domains" mode that boosts without excluding, and a result count or warning when a filter leaves few results.

### FB-04: Standard search cited fewer approved or reference sites
- **Area:** quality, source ranking. **Setting:** `searchResults`, no filters, answers written by a fixed model.
- For each answer with citations, we measured the share of links to approved or reference domains. The averages were 9% for fast, 22% for standard, 24% for deep, 47% for Parallel basic and 48% for Perplexity Search. We did not calculate intervals or check whether each link supported the claim.
- **Customer impact:** the fund's Legal, Tax and Risk users must open a primary source before acting.
- **Suggested fix (guess):** rank official domains higher for regulatory and filing questions.

### FB-05: Deep search took longer without a clear accuracy gain
- **Area:** latency, pricing.
- **Actual, `searchResults` deep:** 57 of 67 against 58 for `standard`, at $0.0689 vs $0.0233 per query and a search p50 of 6.8 s vs 1.8 s (p95 18.1 s). On multi-step rows: 7 vs 9 of 11.
- **Actual, `sourcedAnswer` deep:** 60 of 67, level with Claude native search (60 of 67) at the same $0.055, with p50 20.1 s vs 7.1 s and p95 38.5 s vs 11.4 s.
- **Caveat:** latency comes from the eval run at concurrency 4 on one machine.
- **Customer impact:** in a chat UI, 20 s is the reason to pick Claude native search at equal accuracy and price.
- **Also seen:** `fast` and `standard` have the same list price and no clear accuracy difference (56 vs 58 of 67), so the run gives no reason to pick `standard` over `fast` beyond 2 rows.

## What went well

- **0 errors** in 480 Linkup rows (6 arms, 80 questions each).
- **Legal:** 12 of 12 for linkup-standard, against 9 of 12 for Parallel basic (directional, n=12).
- **Cost:** `fast` and `standard` are the cheapest search arms above 80% accuracy.

## FB-06 | Fund-specific ranking and recent-event coverage

**Proposal for engineering and sales review.** Start with a single Linkup integration. In the 22 December exploratory split, standard search scored 42/42 on static or slow questions and 16/25 on fast-changing ones. Parallel scored 39/42 and 23/25. The fund plans to select one provider.

1. **Customize the assistant first.** Have each desk nominate trusted sources. Reorder returned results using relevance, authority and event date. Keep secondary coverage available. Return claim, publication date, event date, evidence passage and URL. Compare with standard on unseen requests. Track supported claims, completeness, errors, latency and token spend. Reranking cannot recover absent documents. Log missing evidence separately.
2. **Test a Linkup-only escalation.** For time-sensitive questions missing dated evidence, trial a capped vendor-funded retry. Deep search alone scored the same 16/25 as standard. Deep sourced answers scored 20/25 but change the answer writer. Replay a frozen trigger on new cases before pricing a subsidy. Measure incremental correct answers per dollar and p95 including both calls. Any credit or special pricing needs commercial approval.
3. **If quality still falls short**, offer an opt-in second tool in the fund’s chat only if procurement permits. If the chat cannot route, prototype a gateway behind one tool contract. Confirm internal capabilities before promising Linkup-hosted dispatch. Public [search parameters](https://docs.linkup.so/pages/documentation/endpoints/search/reference) do not establish third-party routing or private model tuning. Avoid exclusivity claims about competitors.
4. **Before forwarding any request**, confirm customer authorization, upstream resale terms, data retention and processing requirements. Identify the upstream provider in logs and responses, cap spend, set timeouts and allow customer opt-out. Never silently forward sensitive requests.

| Post hoc dispatch using existing labels | Correct / 67 | Wrong | $ per 10,000 |
|---|---:|---:|---:|
| Linkup standard alone (measured) | 58 | 2 | 233 |
| Parallel basic alone (measured) | 62 | 0 | 298 |
| Parallel for fresh_news only, Linkup otherwise | 63 | 0 | 245 |
| Parallel for fast freshness, Linkup otherwise | 65 | 0 | 262 |
| Perplexity Search for fresh_news only, Linkup otherwise | 61 | 2 | 246 |
| Perplexity Search for fast freshness, Linkup otherwise | 61 | 4 | 260 |
| Perplexity Agent for fresh_news only, Linkup otherwise | 61 | 2 | 205 |
| Perplexity Agent for fast freshness, Linkup otherwise | 65 | 2 | 174 |

**Perplexity tradeoff.** Search keeps the existing answer writer but saves only about $2 per 10,000 versus the broad Parallel split and loses four correct answers. Agent (fast effort, saved as sonar-pro) changes the writer and saves about $87 per 10,000 versus the broad Parallel split using unrounded costs. Evaluate citation support, material errors and answer format before offering that option.

Each simulation selects one saved answer per question before summing total_cost_usd. No second call or routing overhead is included. The broader split has only about $36 per 10,000 requests of headroom against Parallel alone. Measure the cost of classification and operations before building a service. Parallel pricing remains provisional.

## FB-07 | Define time windows before testing freshness routing

The benchmark date was 22 December 2026. The 25 fast-changing questions can change within days or weeks. No fixed number of days separates them from slow questions. The 7 to 30 days in docs/DATASET.md describes typical news requests. Do not use it as a universal threshold.

| Reference question | Start | End |
|---|---|---|
| [tech-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#tech-04) Exchange and [risk-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-04) OFAC | 15 Dec 2026 | 22 Dec 2026 |
| [credit-04](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-04) Chapter 11 | 8 Dec 2026 | 22 Dec 2026 |
| [legal-05](https://tomereldor.github.io/linkup-fund-reports/answers.html#legal-05) SEC litigation and [risk-06](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-06) private credit | 22 Nov 2026 | 22 Dec 2026 |
| [credit-02](https://tomereldor.github.io/linkup-fund-reports/answers.html#credit-02) latest Fed survey | No lower bound | 22 Dec 2026 |

Sources include data/queries.jsonl and runs/2026-12-22/run_meta.json. The run setting recency_days was null. Standard search had no date filter. In the separate routed experiment, nine of 12 fresh_news questions received a lookback of 7, 14, 30, 60, 90 or 180 days. Three had none. Router choices do not define the grading window.

**Proposed work for evaluation engineering.** Record the as-of timestamp, timezone, inclusive bounds, event date and publication date separately. Distinguish calendar periods from rolling windows. For “latest”, verify the newest applicable item as of the request without discarding older valid filings. Agree with desk reviewers on how to classify a changing answer before the next held-out run. Test date filtering independently of depth and domain restrictions. Measure missed events and false “none found” answers before adopting a cutoff.
