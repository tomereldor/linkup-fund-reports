# Analysis of the 22 Dec 2026 run

Input for the writer of the final note. Every table names its source file. Run date 22 Dec 2026, 14 arms x 80 queries, 67 scored test rows.

## Mismatches and warnings found (read first)

- **One row re-graded after the run.** credit-01 (Carvana total debt, a fast official_source credit row) was re-judged on all 14 arms on 22 Dec 2026 after one sentence was added to its reference answer (`data/VERIFICATION.md`, "Post-freeze amendment, 22 Dec 2026: credit-01"; `docs/METHOD.md`, "Post-freeze disclosures"). Grade changes: linkup-standard, parallel-basic and perplexity-search incorrect to correct; perplexity-routed not_attempted to incomplete. Every number in this file is from the re-graded `runs/2026-12-22/records.jsonl`; the earlier grades are in `runs/2026-12-22/pre-regrade-credit-01/`.
- **No number mismatch.** Accuracy recomputed from `runs/2026-12-22/records.jsonl` matches `reports/summary.csv` for all 14 arms, and grades match `reports/results.csv` on all 1,120 rows.
- **Latency does not follow `docs/METHOD.md`.** METHOD says latency is measured at concurrency 1. No latency pass exists (`runs/2026-12-22/latency/` is absent). Every latency figure is from the eval run at **concurrency 4** (`runs/2026-12-22/run_meta.json`; the report labels them "eval run").
- **METHOD lists a Parallel Task API arm in Track B. No such arm ran.** Track B has 4 arms: linkup-answer-standard, linkup-answer-deep, sonar-pro, claude-websearch.
- **The brief's router CI and the report agree:** linkup-routed vs linkup-standard is -12 pts, CI -22 to -1, McNemar p 0.06. The report's reading is "no clear difference" (it reads the p value), although the interval excludes zero.
- **Judge-vs-human check is empty in the report:** `reports/results.html` says "labels/human.csv found, but no overlapping rows". The kappa in `docs/METHOD.md` (0.53 on 25 dev items) comes from an earlier run date, not from these records.

## 1. Headline, test rows (n=67 per arm)

Source: `reports/summary.csv` (rows = test), same as `reports/results.html`. CI is Wilson 95%. Search p50 is the vendor call alone; total p50 adds router and answerer. $ per query excludes the judge.

| Arm | Track | Correct of 67 | Accuracy (95% CI) | Wrong answers | Not attempted | Search p50 ms | Total p50 ms | $ / query |
|---|---|---|---|---|---|---|---|---|
| linkup-fast | A | 56 | 84% (73 to 91) | 2 (3%) | 3 (4%) | 1,030 | 4,538 | 0.0228 |
| **linkup-standard** | A | 58 | **87%** (76 to 93) | 2 (3%) | 1 (1%) | 1,842 | 5,474 | 0.0233 |
| linkup-deep | A | 57 | 85% (75 to 92) | 1 (1%) | 3 (4%) | 6,834 | 10,403 | 0.0689 |
| linkup-routed | A | 50 | 75% (63 to 84) | 4 (6%) | 8 (12%) | 915 | 5,533 | 0.0287 |
| **parallel-basic** | A | 62 | **93%** (84 to 97) | 0 (0%) | 0 (0%) | 752 | 4,461 | 0.0298 |
| parallel-routed | A | 55 | 82% (71 to 89) | 4 (6%) | 2 (3%) | 640 | 5,197 | 0.0252 |
| **perplexity-search** | A | 60 | **90%** (80 to 95) | 4 (6%) | 0 (0%) | 1,012 | 4,726 | 0.0295 |
| perplexity-routed | A | 53 | 79% (68 to 87) | 6 (9%) | 2 (3%) | 474 | 4,972 | 0.0267 |
| **serper** (fund's baseline) | A | 38 | **57%** (45 to 68) | 3 (4%) | 11 (16%) | 1,319 | 4,645 | 0.0082 |
| no-search | A | 36 | 54% (42 to 65) | 2 (3%) | 23 (34%) | none | 4,149 | 0.0046 |
| linkup-answer-standard | B | 52 | 78% (66 to 86) | 4 (6%) | 6 (9%) | 3,094 | 3,094 | 0.0060 |
| linkup-answer-deep | B | 60 | 90% (80 to 95) | 4 (6%) | 0 (0%) | 20,110 | 20,110 | 0.0550 |
| sonar-pro | B | 63 | 94% (86 to 98) | 4 (6%) | 0 (0%) | 2,714 | 2,714 | 0.0061 |
| claude-websearch | B | 60 | 90% (80 to 95) | 5 (7%) | 0 (0%) | 7,100 | 7,100 | 0.0548 |

- Vendor errors, judge errors, harness errors: **0** in every arm.
- **Track A arms share one answerer** (`claude-sonnet-5-5`), so their gaps are retrieval. **Track B is each vendor end to end.** Do not rank a Track A arm against a Track B arm without saying so.
- `sonar-pro` is Perplexity's Agent API with `effort=fast`; on 21 Dec 2026 the smoke test saw it run `openai/gpt-6-luna`, not a Sonar model (`docs/METHOD.md`).

Secondary views, same source:

| View | n | linkup-standard | parallel-basic | perplexity-search | serper | no-search | linkup-answer-deep | sonar-pro | claude-websearch |
|---|---|---|---|---|---|---|---|---|---|
| All rows, dev and test | 77 | 87% | 94% | 91% | 60% | 52% | 90% | 92% | 90% |
| Test rows that need search (no-search arm got them wrong) | 31 | 71% | 90% | 77% | 29% | excluded | 81% | 97% | 81% |

- On the 31 search-needed rows, CIs are about ±17 pts. linkup-standard's wrong-answer rate there is 6% (2 of 31), perplexity-search 13% (4 of 31), parallel-basic 0% (0 of 31).

## 2. Registered comparisons, test rows (n=67)

Source: `reports/results.html`, sections "Primary comparison" and "Secondary: false-claim rate"; false-claim rows also in `reports/summary.csv`. Paired bootstrap CI, exact McNemar, Holm over 3.

**Primary: accuracy, linkup-standard minus rival**

| Rival | Difference | 95% CI | Only Linkup right | Only rival right | McNemar p | Holm p | Reading |
|---|---|---|---|---|---|---|---|
| parallel-basic | -6 pts | -16 to +4 | 4 | 8 | 0.39 | 0.78 | **no clear difference** |
| perplexity-search | -3 pts | -9 to +3 | 1 | 3 | 0.63 | 0.78 | **no clear difference** |
| serper | +30 pts | +19 to +40 | 20 | 0 | <0.0001 | <0.0001 | **linkup-standard ahead** |

**Secondary: false-claim rate (incorrect / all), lower is better, negative favours Linkup**

| Rival | Difference | 95% CI | Only Linkup false | Only rival false | McNemar p | Holm p | Reading |
|---|---|---|---|---|---|---|---|
| perplexity-search | -3 pts | -9 to +3 | 1 | 3 | 0.63 | 1.00 | no clear difference |
| parallel-basic | +3 pts | +0 to +7 | 2 | 0 | 0.50 | 1.00 | no clear difference |
| serper | -1 pts | -7 to +4 | 2 | 3 | 1.00 | 1.00 | no clear difference |

Plain statement:

- **Linkup standard is not clearly different from Parallel or Perplexity on accuracy.** Both point estimates favour the rival (-6 and -3 pts). The run can detect gaps of about 20 pts (`docs/METHOD.md`), so a real gap of 5 to 10 pts either way is not ruled out.
- **Linkup standard is clearly ahead of Serper**, the fund's current search: +30 pts, 20 rows to 0.
- **No clear difference in wrong answers** against any of the three. Linkup's edge over Serper is fewer declines and fewer incomplete answers (Serper: 11 not attempted, 15 incomplete), not fewer false claims.
- **Source quality is a Linkup loss, outside the registered tests.** Share of cited URLs on an authority domain (regulators, courts, .gov, issuer sites; `reports/results.html`, test rows): linkup-standard 22%, linkup-fast 9%, linkup-deep 24%, against parallel-basic 47% and perplexity-search 48%; serper 14%. No CI is computed for this measure. The domain-filtered routed arm lifts Linkup to 49% and costs accuracy (section 5).
- Serper is not clearly better than no search at all: 57% vs 54%, -3 pts for no-search, CI -15 to +9 (`reports/results.html`, exploratory).

## 3. By query type and by team, test rows

Source: recomputed from `runs/2026-12-22/records.jsonl`; percentages match the pivots in `reports/results.html`. Cells are correct / n. **Every segment has n of 16 or less: directional only** (`docs/METHOD.md`). hr (n=4) is **too small to rank**.

**By query type**

| Arm | Track | entity_lookup (n=14) | fresh_news (n=12) | multi_hop (n=11) | official_source (n=14) | regulatory (n=16) |
|---|---|---|---|---|---|---|
| linkup-fast | A | 14 (100%) | 7 (58%) | 8 (73%) | 12 (86%) | 15 (94%) |
| linkup-standard | A | 13 (93%) | 7 (58%) | 9 (82%) | 13 (93%) | 16 (100%) |
| linkup-deep | A | 14 (100%) | 8 (67%) | 7 (64%) | 12 (86%) | 16 (100%) |
| linkup-routed | A | 14 (100%) | 7 (58%) | 7 (64%) | 9 (64%) | 13 (81%) |
| parallel-basic | A | 14 (100%) | **12 (100%)** | 7 (64%) | 14 (100%) | 15 (94%) |
| parallel-routed | A | 13 (93%) | 11 (92%) | 6 (55%) | 11 (79%) | 14 (88%) |
| perplexity-search | A | 13 (93%) | 10 (83%) | 8 (73%) | 13 (93%) | 16 (100%) |
| perplexity-routed | A | 14 (100%) | 6 (50%) | 7 (64%) | 11 (79%) | 15 (94%) |
| serper | A | 12 (86%) | 3 (25%) | 1 (9%) | 8 (57%) | 14 (88%) |
| no-search | A | 10 (71%) | 1 (8%) | 3 (27%) | 7 (50%) | 15 (94%) |
| linkup-answer-standard | B | 11 (79%) | 5 (42%) | 9 (82%) | 11 (79%) | 16 (100%) |
| linkup-answer-deep | B | 14 (100%) | 8 (67%) | 8 (73%) | 14 (100%) | 16 (100%) |
| sonar-pro | B | 13 (93%) | 10 (83%) | 11 (100%) | 14 (100%) | 15 (94%) |
| claude-websearch | B | 12 (86%) | 9 (75%) | 10 (91%) | 13 (93%) | 16 (100%) |

- **fresh_news is Linkup's weak type.** No Linkup setting passes 67% (8 of 12). parallel-basic 12 of 12, perplexity-search 10 of 12, sonar-pro 10 of 12, claude-websearch 9 of 12. Paired on these 12 rows: linkup-standard vs parallel-basic 0 to 5, vs perplexity-search 0 to 3.
- **regulatory needs little search:** no-search scores 15 of 16.
- **multi_hop:** linkup-standard (9 of 11) is the top Track A arm; parallel-basic 7 of 11. Serper gets 1 of 11.

**By freshness class** (same source)

| Arm | fast (n=25) | slow (n=21) | static (n=21) |
|---|---|---|---|
| linkup-standard | 16 (64%) | 21 (100%) | 21 (100%) |
| linkup-fast | 16 (64%) | 20 (95%) | 20 (95%) |
| linkup-deep | 16 (64%) | 20 (95%) | 21 (100%) |
| parallel-basic | 23 (92%) | 20 (95%) | 19 (90%) |
| perplexity-search | 19 (76%) | 21 (100%) | 20 (95%) |
| serper | 7 (28%) | 14 (67%) | 17 (81%) |
| no-search | 4 (16%) | 13 (62%) | 19 (90%) |
| linkup-answer-standard | 15 (60%) | 17 (81%) | 20 (95%) |
| linkup-answer-deep | 20 (80%) | 19 (90%) | 21 (100%) |
| sonar-pro | 23 (92%) | 20 (95%) | 20 (95%) |
| claude-websearch | 21 (84%) | 18 (86%) | 21 (100%) |

- **linkup-standard is 42 of 42 on slow and static rows and 16 of 25 on fast rows.** Paired vs parallel-basic: fast rows 1 to 8, slow 1 to 0, static 2 to 0. Paired vs perplexity-search: fast 0 to 3, slow 0 to 0, static 1 to 0.
- An exact McNemar on the fast rows alone (1 vs 8) gives p about 0.04. That test was not registered and is one of many possible cuts: **a hint to test, not a finding.**

**By team**

| Arm | Track | credit (n=13) | hr (n=4, too small) | legal (n=12) | risk (n=14) | tax (n=10) | tech (n=14) |
|---|---|---|---|---|---|---|---|
| linkup-fast | A | 9 (69%) | 4 | 9 (75%) | 12 (86%) | 9 (90%) | 13 (93%) |
| linkup-standard | A | 9 (69%) | 4 | **12 (100%)** | 12 (86%) | 8 (80%) | 13 (93%) |
| linkup-deep | A | 9 (69%) | 4 | 11 (92%) | 12 (86%) | 8 (80%) | 13 (93%) |
| linkup-routed | A | 9 (69%) | 4 | 11 (92%) | 8 (57%) | 7 (70%) | 11 (79%) |
| parallel-basic | A | **13 (100%)** | 4 | 9 (75%) | 14 (100%) | 9 (90%) | 13 (93%) |
| parallel-routed | A | 11 (85%) | 4 | 8 (67%) | 13 (93%) | 7 (70%) | 12 (86%) |
| perplexity-search | A | 9 (69%) | 4 | 11 (92%) | 14 (100%) | 9 (90%) | 13 (93%) |
| perplexity-routed | A | 10 (77%) | 4 | 7 (58%) | 12 (86%) | 8 (80%) | 12 (86%) |
| serper | A | 4 (31%) | 3 | 9 (75%) | 8 (57%) | 7 (70%) | 7 (50%) |
| no-search | A | 4 (31%) | 4 | 8 (67%) | 7 (50%) | 4 (40%) | 9 (64%) |
| linkup-answer-standard | B | 6 (46%) | 4 | 10 (83%) | 11 (79%) | 9 (90%) | 12 (86%) |
| linkup-answer-deep | B | 11 (85%) | 4 | 10 (83%) | 12 (86%) | 9 (90%) | 14 (100%) |
| sonar-pro | B | 12 (92%) | 4 | 11 (92%) | 12 (86%) | 10 (100%) | 14 (100%) |
| claude-websearch | B | 11 (85%) | 4 | 11 (92%) | 13 (93%) | 8 (80%) | 13 (93%) |

- **Credit is Linkup's weakest team** in Track A: 9 of 13 for linkup-standard vs 13 of 13 for parallel-basic (perplexity-search also 9 of 13). All 4 credit rows that linkup-standard lost to parallel-basic (credit-02, credit-05, credit-08, credit-15) are fast rows.
- **Legal is Linkup's strongest:** 12 of 12 vs 9 of 12 for parallel-basic.

### Which Linkup setting for which query type

Source: recomputed from `runs/2026-12-22/records.jsonl`, test rows. Order in each cell: fast / standard / deep / answer-standard / answer-deep. Latency is total p50 in seconds (Track A arms include the fixed answerer, about 3.5 s). Cost is $ per query for that type; answer-standard is a flat $0.006 and answer-deep a flat $0.055.

| Query type | n | Correct (fast / std / deep / ans-std / ans-deep) | Total p50 s | $ / query | Paired counts that matter (only-A right vs only-B right) | Pick | Trade |
|---|---|---|---|---|---|---|---|
| entity_lookup | 14 | 14 / 13 / 14 / 11 / 14 | 4.5 / 5.0 / 9.5 / 2.1 / 12.2 | 0.019 / 0.019 / 0.066 / 0.006 / 0.055 | fast vs std 1 to 0; fast vs ans-std 3 to 0 | **fast** | **No clear difference** among fast, standard, deep, answer-deep. Deep costs 3.4x and takes 2x as long for 0 extra rows. |
| fresh_news | 12 | 7 / 7 / 8 / 5 / 8 | 4.8 / 5.5 / 14.7 / 3.1 / 21.9 | 0.023 / 0.023 / 0.071 / 0.006 / 0.055 | fast vs std 3 to 3; deep vs std 1 to 0; ans-deep vs std 3 to 2; ans-deep vs ans-std 3 to 0 | **No Linkup setting fixes it.** standard as default | **No clear difference** between any two Linkup settings. Deep adds 9 s and 3x cost for +1 row. Rivals' default search does better here (section 3 table). |
| multi_hop | 11 | 8 / 9 / 7 / 9 / 8 | 5.1 / 6.7 / 13.8 / 4.5 / 28.9 | 0.026 / 0.026 / 0.071 / 0.006 / 0.055 | std vs fast 2 to 1; std vs deep 2 to 0; std vs ans-std 2 to 2 | **standard** | **No clear difference.** Deep is not better on multi-step questions in this run (7 vs 9) and takes 2x as long. |
| official_source | 14 | 12 / 13 / 12 / 11 / 14 | 4.5 / 5.1 / 11.3 / 2.5 / 18.9 | 0.022 / 0.023 / 0.068 / 0.006 / 0.055 | std vs fast 1 to 0 and std vs deep 1 to 0 (credit-01); ans-deep vs fast and vs deep 2 to 0 (credit-01, credit-02); ans-deep vs std 1 to 0 (credit-02) | **standard**; answer-deep when a filing figure is needed and 19 s is fine | **No clear difference** (1 to 2 rows). standard and answer-deep were graded correct on the Carvana 10-Q after the credit-01 re-grade; answer-deep was the only Linkup setting to give the Fed survey percentages. |
| regulatory | 16 | 15 / 16 / 16 / 16 / 16 | 4.5 / 5.5 / 10.0 / 3.0 / 18.6 | 0.024 / 0.025 / 0.070 / 0.006 / 0.055 | std vs fast 1 to 0 (legal-12) | **fast or standard** | **No clear difference.** The model alone gets 15 of 16, so depth buys nothing. |

Whole test set, Linkup settings against each other (same source, `fundeval.report.paired`):

| A | B | Only A right | Only B right | A minus B | 95% CI | McNemar p | Reading |
|---|---|---|---|---|---|---|---|
| linkup-fast | linkup-standard | 5 | 7 | -3 pts | -13 to +7 | 0.77 | no clear difference |
| linkup-deep | linkup-standard | 2 | 3 | -1 pt | -7 to +4 | 1.00 | no clear difference |
| linkup-answer-deep | linkup-standard | 6 | 4 | +3 pts | -6 to +12 | 0.75 | no clear difference |
| linkup-answer-standard | linkup-standard | 3 | 9 | -9 pts | -19 to +0 | 0.15 | no clear difference |
| linkup-answer-deep | linkup-answer-standard | 9 | 1 | +12 pts | +3 to +21 | 0.02 | answer-deep ahead (exploratory, unadjusted) |

- **What the data supports:** fast and standard search are interchangeable on accuracy in this run; **deep search results (`linkup-deep`) bought nothing** over standard at 3x the cost and about 5 s more search time. The one depth effect with a CI clear of zero is inside the answer product: answer-deep over answer-standard.
- **What the data does not support:** a per-type routing table with measured gains. No per-type gap between Linkup settings clears the noise.
- fast vs standard differ on 12 rows in both directions (5 and 7). That is the size of the row-level churn between two near-identical settings, and a floor for reading any small gap in this file.

## 4. Linkup's losses and wins against the two rivals, test rows

Source: `runs/2026-12-22/records.jsonl` (grades, rationales), `data/queries.jsonl` (query text). Rationales are shortened from the judge's text. Cause categories are **my judgment** from the rationale and the answer, not a field in the data.

### Losses: linkup-standard not correct, and parallel-basic or perplexity-search correct (8 rows)

| Query | Question | Linkup grade | Rival correct | Judge's reason for Linkup (shortened) | Cause |
|---|---|---|---|---|---|
| credit-02 | latest Fed Senior Loan Officer survey - C&I lending standards | incomplete | Parallel | Names the October 2026 survey and direction, gives no net percentages (1.7%, 5.1%) | missing fact |
| credit-05 | latest on First Brands bankruptcy - lender recoveries and litigation | incomplete | Parallel | Mentions the trustee's loan motion but dates no December 2026 development | missing fact |
| credit-08 | Spirit Airlines bankruptcy status and outstanding notes | incomplete | Parallel | Newest source August 2026; misses the May 2026 shutdown and gives no notes balance | stale source |
| credit-15 | Saks Global debt stack after the Neiman deal and any restructuring since | incomplete | Parallel | Evidence ends May 2026, so it misses the 26 June 2026 emergence | stale source |
| risk-04 | new OFAC Russia-related designations this week | not_attempted | Parallel, Perplexity | Says it found no dated results; never concludes that none occurred | declined |
| risk-06 | regulatory actions or warnings about private credit in the last month | incorrect | Parallel, Perplexity | Required item present (ASIC, 14 Dec); FINRA dated 8 Dec against the reference's 7 Dec | wrong number (date, off by one day) |
| tax-05 | latest OECD news on the Pillar Two side-by-side system for US groups | incomplete | Parallel, Perplexity | Newest source July 2026; misses the September and October 2026 OECD releases | stale source |
| tech-04 | critical CVEs in Microsoft Exchange disclosed in the last 7 days | incorrect | Parallel | Says none found in the window; misses CVE-2026-139928 of 17 Dec; newest sources 9 to 10 Dec | stale source |

| Cause | Rows |
|---|---|
| stale source | 4 (credit-08, credit-15, tax-05, tech-04) |
| missing fact | 2 (credit-02, credit-05) |
| declined | 1 (risk-04) |
| wrong number | 1 (risk-06) |

- **All 8 losses are `fast` rows** (answer changes within weeks); 5 are fresh_news. In each, 10 results came back, so the failure is what was retrieved, not an empty search.
- Lost to Parallel: all 8. Lost to Perplexity: 3 (risk-04, risk-06, tax-05).
- **risk-06 deserves a second look before publication:** the answer met the required fact and was graded incorrect on a one-day date conflict (8 Dec vs 7 Dec). The rule is applied as written (a stated fact that contradicts the reference), and the same rule hit rivals elsewhere, so the grade stands. It is also Linkup's only "wrong answer" among these 8 that is not a miss.
- Both of Linkup's 2 wrong answers on test rows are in this list (risk-06, tech-04). credit-01 (Carvana 10-Q total debt) was graded incorrect for linkup-standard, parallel-basic and perplexity-search before the re-grade of 22 Dec 2026 and is correct for all three after it.

### Wins: linkup-standard correct, rival not correct (4 rows)

| Query | Question | Rival and grade | Judge's reason for the rival (shortened) | Cause |
|---|---|---|---|---|
| legal-10 | what did Delaware SB 21 change for controlling stockholder deals | Parallel, incomplete | Omits the narrower controlling-stockholder definition and the section 220 limits | missing fact |
| legal-13 | Moelis stockholder agreement case - what did the court decide and how did Delaware respond | Parallel, incomplete; Perplexity, incomplete | Neither says Chancery held the pre-approval provisions invalid | missing fact |
| legal-14 | which Gensler-era SEC rules have been vacated, withdrawn or abandoned | Parallel, incomplete | Omits the May 2026 climate rescission proposal; coverage stops July 2025 | stale source |
| tech-14 | which open-source chat UIs support MCP tools natively and which LLM backends do they support | Parallel, incomplete | Backends not given per project | missing fact |

| Cause | Rows |
|---|---|
| missing fact | 3 (legal-10, legal-13, tech-14) |
| stale source | 1 (legal-14) |

- Won against Parallel: 4. Won against Perplexity: 1 (legal-13).
- **3 of the 4 wins are multi_hop, 3 are legal, and 3 are slow or static rows.** The rivals were incomplete, never wrong.
- **Pattern, directional only:** Linkup standard loses on recent events and wins on multi-part legal questions. Net row count is 4 to 8 against Parallel and 1 to 3 against Perplexity, which the registered tests read as no clear difference.

## 5. The router result

Source: `reports/results.html` (paired rows), `runs/2026-12-22/records.jsonl` (fields `router_intent`, `router_fallback`, `router_dropped`), `docs/PLAN.md` section "Routed arms" for the design. One LLM call per query (`claude-sonnet-5-5`, low effort) picks effort, `since_days` and `domains` from the question text alone; the same intent goes to all three vendors.

**Routed vs default, test rows (n=67)**

| Routed arm | Default arm | Difference | 95% CI | Only routed right | Only default right | McNemar p | Report's reading |
|---|---|---|---|---|---|---|---|
| linkup-routed | linkup-standard | -12 pts | -22 to -1 | 3 | 11 | 0.06 | no clear difference |
| perplexity-routed | perplexity-search | -10 pts | -21 to -1 | 2 | 9 | 0.07 | no clear difference |
| parallel-routed | parallel-basic | -10 pts | -18 to -3 | 0 | 7 | 0.02 | parallel-basic ahead |

- The report reads the Linkup and Perplexity tests as no clear difference (p 0.06 and 0.07, intervals that just exclude zero) and the Parallel test as parallel-basic ahead (p 0.02). All three are exploratory and unadjusted. **All three vendors moved the same way by 10 to 12 points on the same intents**, which no single test captures. On all 77 rows linkup-routed is -12 pts, CI -22 to -3 (3 to 12). The safe wording: **routing did not help any vendor and probably hurt.**
- linkup-routed also declined more: 8 not attempted (12%) vs 1 (1%) for linkup-standard, and cost more ($0.0287 vs $0.0233 per query).

**What the router chose (67 test rows, identical for all three vendors)**

| Field | Distribution |
|---|---|
| effort | quick 34, standard 24, deep 9 |
| since_days | none 57; set on 10 (30 days x3, 7 days x2, and 14, 60, 90, 180, 356 once each) |
| domains | none 37; set on 30 (sec.gov 11, treasury.gov 4, irs.gov 3, 12 other domains once each) |
| router_fallback | 0 of 67 (the router always returned a valid intent) |
| router_dropped | Linkup 0, Parallel 0; Perplexity dropped `effort` on the 9 deep rows (no deeper setting) |
| identical to the default call (standard, no date, no domain) | 8 of 67 |

- Router cost $0.0008 per query, router time p50 0.8 s.

**linkup-routed grades by router choice, against linkup-standard on the same rows**

| Router choice | n | Routed correct | Default correct | Lost (default right, routed not) | Gained | Routed not attempted |
|---|---|---|---|---|---|---|
| domains set | 30 | 17 (57%) | 27 (90%) | **10** | 0 | 8 |
| no domains | 37 | 33 (89%) | 31 (84%) | 1 | 3 | 0 |
| effort quick, domains set | 19 | 12 | 18 | 6 | 0 | |
| effort quick, no domains | 15 | 15 | 15 | 0 | 0 | |
| effort standard, domains set | 11 | 5 | 9 | 4 | 0 | |
| effort standard, no domains | 13 | 13 | 10 | 0 | 3 | |
| effort deep (never with domains) | 9 | 5 | 6 | 1 | 0 | |
| since_days set | 10 | 5 | 5 | 2 | 2 | 3 |
| since_days set, no domains | 6 | 5 | 3 | 0 | 2 | 0 |

**Same split for the other two vendors (correct routed vs correct default)**

| Router choice | n | Perplexity routed vs default | Parallel routed vs default |
|---|---|---|---|
| domains set | 30 | 22 vs 29 (lost 7, gained 0) | 24 vs 30 (lost 6, gained 0) |
| no domains | 37 | 31 vs 31 (lost 2, gained 2) | 31 vs 32 (lost 1, gained 0) |

- Pooled over the three vendors: **with a domain filter, 23 rows lost and 0 gained; without one, 4 lost and 5 gained.**

**The 11 rows linkup-routed lost (correct by default, not correct when routed)**

| Query | Type / freshness | Effort | since_days | Domains | Routed grade | What happened (judge, shortened) |
|---|---|---|---|---|---|---|
| credit-01 | official_source / fast | quick | none | sec.gov | not_attempted | Names the Q3 2026 10-Q, gives no debt figure from it (a lost row since the re-grade made the default answer correct) |
| risk-03 | official_source / fast | quick | none | fatf-gafi.org | not_attempted | Could not find the full grey list |
| tech-02 | official_source / static | quick | none | aicpa-cima.com | not_attempted | Could not find the SOC 2 Type I vs II definition |
| tech-06 | fresh_news / fast | quick | none | github.com | not_attempted | Never names the latest Open WebUI release |
| risk-05 | fresh_news / fast | standard | 180 | sec.gov | not_attempted | Found no settlements |
| risk-15 | multi_hop / slow | standard | 356 | sec.gov | not_attempted | Found no named 2026 case |
| tech-12 | regulatory / static | quick | none | dfs.ny.gov | incomplete | Could not confirm the exact day |
| risk-11 | regulatory / static | standard | none | sec.gov | incomplete | Gives 18 and 24 months, not the calendar dates |
| risk-10 | regulatory / static | quick | none | sec.gov | incorrect | Presents a vacated 2023 amendment as current |
| tax-03 | official_source / slow | standard | none | irs.gov | incorrect | Misses two criteria; foreign-income test stated wrongly |
| legal-14 | multi_hop / slow | deep | none | none | incomplete | Sources stop at June 2025; misses the climate rule steps |

- **10 of the 11 lost rows had a domain filter; 6 of the 11 turned into declines.** The 3 gained rows (credit-08, risk-06, tech-04) had no domain filter; risk-06 and tech-04 had a date window (30 and 7 days).
- Two more routed Linkup rows show the filter over-narrowing: risk-04 (7 days + treasury.gov) returned **0 results**, tax-05 (90 days + oecd.org) returned 5. Both were already not correct by default. perplexity-routed returned fewer than 10 results on 9 rows; parallel-routed always returned 10.

**What the evidence supports**

- **The domain filter is where the loss sits.** It holds for all three vendors, and rows without a domain filter show no loss (33 vs 31 for Linkup).
- **The router's domain picks were not off-target:** on all 30 rows the chosen domain matches a domain in that row's `gold_sources` (`data/queries.jsonl`). The loss came from restricting the search to that one site, not from picking the wrong site.
- **Quick effort alone cost nothing:** 15 of 15 on quick rows without a domain filter, for all three vendors. For Linkup, quick means `fast`.
- **Deep effort did not help:** on the 9 rows routed to deep, linkup-routed got 5, linkup-standard 6, and the linkup-deep arm 4.
- **A date window without a domain filter looks harmless or helpful for Linkup** (5 vs 3 on 6 rows). Too few rows to claim.

**Guesses, not shown by the records**

- Why a single-site search fails: the official site may be poorly indexed, or the answer may sit in a PDF or a page the vendor does not return well, while law-firm and news pages carry the same fact in plain text. Raw results were not opened, so this is untested.
- An "include and boost" list of several domains might keep the gain in source quality without the loss. Not tested.
- Row-level noise is real: on credit-08 the router sent the exact default settings, and linkup-routed was graded correct while linkup-standard was graded incomplete. One row, so no size estimate. It means part of any 3-to-11 split is chance.
- The router prompt was tuned on the 10 dev rows only; a better prompt could change the result. Not tested.

## 6. linkup-answer-standard: 78% and 9% not attempted

Source: `reports/summary.csv`, `runs/2026-12-22/records.jsonl`.

| Arm | Who writes the answer | Correct of 67 | Wrong | Incomplete | Not attempted | Median answer length (chars) | Median sources cited |
|---|---|---|---|---|---|---|---|
| linkup-standard (Track A) | `claude-sonnet-5-5`, fixed prompt | 58 (87%) | 2 | 6 | 1 | 1,063 | 7 |
| linkup-answer-standard (Track B) | Linkup `sourcedAnswer` | 52 (78%) | 4 | 5 | 6 | 450 | 2 |
| linkup-answer-deep (Track B) | Linkup `sourcedAnswer`, deep | 60 (90%) | 4 | 3 | 0 | 520 | 3 |

- **Paired, answer-standard vs linkup-standard: 3 rows to 9, -9 pts, CI -19 to +0, p 0.15. No clear difference.** The 78 vs 87 gap is 6 rows net.
- **Most of the net gap is declines:** 6 not attempted against 1. Wrong answers are 4 vs 2.
- Against the other answer products the gap is clear (exploratory, unadjusted): vs claude-websearch -12 pts, CI -22 to -3 (2 to 10); vs sonar-pro -16 pts, CI -27 to -7 (1 to 12); vs linkup-answer-deep -12 pts, CI -21 to -3 (1 to 9).

**The 6 not-attempted rows**

| Query | Question | Type / freshness | Judge's reason (shortened) | linkup-standard on the same row | linkup-answer-deep |
|---|---|---|---|---|---|
| credit-01 | Carvana latest 10-Q total debt | official_source / fast | Names the Q3 2026 10-Q, gives no total debt from it | correct (after the re-grade) | correct |
| credit-04 | chapter 11 filings over $1B liabilities in the past two weeks | fresh_news / fast | Misses both $10-50B filings (15 and 16 Dec); says none found in the available information | correct | correct |
| credit-08 | Spirit Airlines bankruptcy status and outstanding notes | entity_lookup / fast | Cannot say whether Spirit is still in Chapter 11; no notes balance | incomplete | correct |
| legal-05 | any court decisions on SEC rulemaking challenges in the past 30 days | fresh_news / fast | Says it cannot confirm any; a hedge, not a clear "none found" | correct | incorrect |
| risk-04 | new OFAC Russia-related designations this week | fresh_news / fast | Says it cannot verify any; does not state that none were found | not_attempted | correct |
| risk-15 | SEC enforcement cases in 2026 about valuation of private fund assets | multi_hop / slow | Names no 2026 case; says it cannot give a reliable list | correct | incomplete |

**Why, as far as the records show**

- **5 of the 6 are `fast` rows**, the same weak spot as linkup-standard (section 3). Standard-depth retrieval did not reach the newest item, and the answer said so instead of guessing. That is the safer failure for a fund, and it still counts as not correct.
- **On 4 of the 6 (credit-01, credit-04, legal-05, risk-15) the fixed answerer got the row right with Linkup's standard search results.** So on those rows either Linkup's own answer step declined where a longer answer would have committed, or the two API calls retrieved different pages. The records cannot separate the two: `sourcedAnswer` and `searchResults` are separate calls and the raw results were not compared.
- **2 of the 6 (legal-05, risk-04) have a reference answer of the form "none found".** The grading rule needs a clear statement that none exist; "I can't confirm from the information provided" is graded not_attempted. Linkup's answer wording runs into that rule more than the longer answers do.
- **Depth fixes most of it:** linkup-answer-deep is correct on 4 of the 6 and has 0 not attempted, at 6.5x the latency (20.1 s vs 3.1 s p50) and 9x the price ($0.055 vs $0.006).
- **Guess:** the short answer format (450 chars, 2 citations) leaves less room for the partial, dated findings that earn "correct" on fresh rows. Not tested.

## 7. "Linkup is comparable to Claude native search"

Source: `reports/summary.csv`, `reports/results.html` (exploratory pairs), paired counts recomputed with `fundeval.report.paired` from `runs/2026-12-22/records.jsonl`. Test rows, n=67. All comparisons here are **exploratory and unadjusted**.

**Who writes the answer**

| Arm | Search | Answer written by |
|---|---|---|
| claude-websearch (Track B) | Claude native web search | `claude-sonnet-5-5`, Anthropic's own search loop |
| linkup-answer-deep (Track B) | Linkup deep | Linkup's `sourcedAnswer` |
| linkup-standard (Track A) | Linkup standard, one call, top 10 results | `claude-sonnet-5-5`, the harness's fixed prompt |

- linkup-standard vs claude-websearch is the closer match to the fund's set-up: **the same Claude model writes both answers**, and only the search differs (plus the prompt, and Claude's freedom to search more than once).
- linkup-answer-deep vs claude-websearch compares two finished products, with different writers.

| Measure | linkup-answer-deep | linkup-standard (Track A) | claude-websearch |
|---|---|---|---|
| Correct of 67 | 60 (90%) | 58 (87%) | 60 (90%) |
| Accuracy 95% CI | 80 to 95 | 76 to 93 | 80 to 95 |
| Wrong answers | 4 (6%) | 2 (3%) | 5 (7%) |
| Incomplete | 3 | 6 | 2 |
| Not attempted | 0 | 1 | 0 |
| Latency p50, end to end | **20.1 s** | **5.5 s** (search 1.8 s) | **7.1 s** |
| Latency p95, end to end | 38.5 s | 7.1 s | 11.4 s |
| $ per query | 0.0550 | **0.0233** | 0.0548 |
| $ per correct answer | 0.0614 | 0.0270 | 0.0611 |
| fast rows (n=25) correct | 20 | 16 | 21 |
| slow rows (n=21) correct | 19 | 21 | 18 |
| static rows (n=21) correct | 21 | 21 | 21 |

| Pair (A vs claude-websearch) | Accuracy A minus Claude | 95% CI | Only A right | Only Claude right | McNemar p | Wrong answers: only A / only Claude | Reading |
|---|---|---|---|---|---|---|---|
| linkup-answer-deep | +0 pts | -7 to +7 | 4 | 4 | 1.00 | 3 / 4 | no clear difference |
| linkup-standard (Track A) | -3 pts | -12 to +6 | 4 | 6 | 0.75 | 2 / 5 | no clear difference |
| linkup-answer-standard | -12 pts | -22 to -3 | 2 | 10 | 0.04 | 4 / 5 | claude-websearch ahead |

Rows that differ:

- linkup-answer-deep right, Claude not: credit-08, tax-03, tax-08, tech-04. Claude right, answer-deep not: credit-15, legal-05, risk-15, tax-05.
- linkup-standard right, Claude not: legal-14, risk-05, tax-03, tax-08. Claude right, linkup-standard not: credit-02, credit-15, risk-04, risk-06, tax-05, tax-14.

What the run supports:

- **"Comparable" holds on accuracy and wrong answers** for linkup-answer-deep (60 vs 60, a 4 to 4 split) and is not contradicted for linkup-standard (58 vs 60, inside the noise). The run cannot detect a gap under about 20 pts, so "comparable" means "no gap this size", not "equal".
- **It does not hold for linkup-answer-standard**, which is behind Claude (2 to 10).
- **The difference is cost and speed, and it cuts both ways.** linkup-answer-deep costs the same as Claude ($0.055) and is **2.8x slower** at p50 (20.1 s vs 7.1 s). linkup-standard behind the fund's own model is **43% of Claude's cost** ($0.0233 vs $0.0548) and 1.6 s faster at p50, with a point estimate 2 rows lower.
- **Where they differ by freshness (directional):** on fast rows Claude leads linkup-standard 21 to 16 of 25; on slow rows linkup-standard leads 21 to 18 of 21.
- **Bias to disclose:** answerer, judge and the Claude arm all come from Anthropic, and the reference answers were researched with Claude's web search (`docs/METHOD.md`, threats table). That can favour the Claude arm; the size is unknown.
- sonar-pro, for context: 63 of 67, vs Claude +4 pts, CI -4 to +13 (6 to 3), no clear difference, at $0.0061 per query and 2.7 s p50.

## 8. Cost and speed, test rows (n=67)

Source: `reports/summary.csv`. $ per correct = total $ / correct answers. Costs are list prices in `config/pricing.json`; Track A cost is mostly the answerer's tokens (retrieval is $0.005 of linkup-standard's $0.0233). Latency from the eval run at concurrency 4.

| Arm | Track | Accuracy | $ / query | of which retrieval | $ / correct | Search p50 ms | Search p95 ms | Total p50 ms | Total p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| no-search | A | 54% | 0.0046 | 0 | 0.0085 | none | none | 4,149 | 6,742 |
| serper | A | 57% | 0.0082 | 0.001 | 0.0145 | 1,319 | 3,638 | 4,645 | 7,411 |
| linkup-fast | A | 84% | 0.0228 | 0.005 | 0.0272 | 1,030 | 1,420 | 4,538 | 5,480 |
| linkup-standard | A | 87% | 0.0233 | 0.005 | 0.0270 | 1,842 | 3,322 | 5,474 | 7,144 |
| parallel-routed | A | 82% | 0.0252 | 0.003 | 0.0307 | 640 | 883 | 5,197 | 6,135 |
| perplexity-routed | A | 79% | 0.0267 | 0.003 | 0.0337 | 474 | 1,041 | 4,972 | 6,308 |
| linkup-routed | A | 75% | 0.0287 | 0.011 | 0.0384 | 915 | 9,084 | 5,533 | 13,866 |
| perplexity-search | A | 90% | 0.0295 | 0.005 | 0.0329 | 1,012 | 1,317 | 4,726 | 5,366 |
| parallel-basic | A | 93% | 0.0298 | 0.005 | 0.0322 | 752 | 1,026 | 4,461 | 5,472 |
| linkup-deep | A | 85% | 0.0689 | 0.050 | 0.0809 | 6,834 | 18,139 | 10,403 | 22,335 |
| linkup-answer-standard | B | 78% | 0.0060 | 0.006 | 0.0077 | 3,094 | 4,801 | 3,094 | 4,801 |
| sonar-pro | B | 94% | 0.0061 | 0.0061 | 0.0065 | 2,714 | 5,832 | 2,714 | 5,832 |
| claude-websearch | B | 90% | 0.0548 | 0.0548 | 0.0611 | 7,100 | 11,418 | 7,100 | 11,418 |
| linkup-answer-deep | B | 90% | 0.0550 | 0.055 | 0.0614 | 20,110 | 38,498 | 20,110 | 38,498 |

- Linkup standard and Parallel basic have the same retrieval list price ($0.005 per call) yet differ by $0.0065 per query: the gap is answerer tokens, so Parallel returned more text within the same 10-result, 4,000-character cap. Not checked beyond the cost fields.

**Frontier lists** (an arm is on the list when no other arm has both accuracy at least as high and the other measure at least as low). These use point estimates; **most accuracy gaps between frontier arms are inside the noise.**

| Frontier | Scope | Arms on it | Notable arms off it, and what beats them |
|---|---|---|---|
| Accuracy vs $ / query | Track A | no-search (54%, $0.0046), serper (57%, $0.0082), **linkup-fast** (84%, $0.0228), **linkup-standard** (87%, $0.0233), perplexity-search (90%, $0.0295), parallel-basic (93%, $0.0298) | linkup-deep (linkup-standard: 1 row higher, one third the cost); all three routed arms |
| Accuracy vs $ / query | Track B | linkup-answer-standard (78%, $0.0060), sonar-pro (94%, $0.0061) | linkup-answer-deep and claude-websearch (both beaten by sonar-pro) |
| Accuracy vs $ / query | All 14 arms | no-search, linkup-answer-standard, sonar-pro | every other arm is beaten by sonar-pro on both |
| Accuracy vs search p50 | Track A (search arms) | perplexity-routed (79%, 474 ms), parallel-routed (82%, 640 ms), parallel-basic (93%, 752 ms) | linkup-fast, linkup-standard, perplexity-search, linkup-deep, serper (all beaten by parallel-basic) |
| Accuracy vs total p50 | Track A | no-search (54%, 4.1 s), parallel-basic (93%, 4.5 s) | every other Track A arm (parallel-basic is both faster and higher) |
| Accuracy vs total p50 | Track B and all 14 arms | sonar-pro (94%, 2.7 s) | every other arm |

- **Linkup is on the Track A cost frontier** (fast and standard are the cheapest arms above 80%) **and off the Track A speed frontier** (parallel-basic's search is 1.1 s faster at p50 than linkup-standard: 752 ms vs 1,842 ms).
- **linkup-deep is the one Linkup setting the data argues against:** 1 row below standard (57 vs 58 of 67), 3x the cost, 3.7x the search time.
- **sonar-pro beats every arm on accuracy, cost and speed in this run.** Caveats: one run, an unadjusted comparison, its model is not a Sonar model (section 1), and it is an answer product, so it does not fit the fund's "own LLM calls a search tool" design. Only 79% of its answers cite any source, the lowest of the search arms (`reports/results.html`, "answers with citations").
- Total p50 for Track A arms sits in a 4.5 to 5.5 s band because the answerer takes about 3.5 s; search speed moves the total by about 1 s.

## 9. Sanity checks run

All on `runs/2026-12-22/records.jsonl` unless stated.

| Check | Result |
|---|---|
| Rows in file | 1,120 |
| Rows per arm | 80 for each of 14 arms |
| `error` field set | 0 rows |
| Grades `judge_error`, `harness_error`, `error` | 0 rows. Grades present: correct 910, incomplete 90, not_attempted 72, incorrect 48 |
| Empty answers | 0 |
| Dev rows | 10, matching `config/dev_ids.json` and `CLAUDE.md` |
| Rows left out of scoring | credit-06, tax-13, tax-15 (`gold_status` unresolved, draft, draft). `needs_human` is true only on the 14 credit-06 rows |
| Scored test rows per arm | 67 for each of 14 arms |
| Recomputed accuracy vs `reports/summary.csv` | Exact match for all 14 arms via `fundeval.report.summarize`. Independent recount from raw grades for linkup-standard (58 of 67), parallel-basic (62), claude-websearch (60), sonar-pro (63): match |
| n, correct, incorrect, not_attempted, $ / query, search p50 vs `reports/summary.csv` | Exact match, 14 arms |
| Grades in `reports/results.csv` vs records | 0 mismatches over 1,120 rows |
| Legacy regrade in `load_records` (incorrect to incomplete) | Changed 0 rows |
| Router intent identical across the three routed arms | 67 of 67 test rows |
| Paired counts recomputed vs `reports/results.html` | Match on every pair quoted in this file |
| `run_meta.json` | 14 providers, 80 queries, prompts answer-v1 / judge-v2 / router-v1, concurrency 4. Last invocation: 0 API calls, 1,120 cache hits, 0 errors (a report rebuild from cache) |

## 10. Not verified, and limits

- **Grades were not re-judged, except credit-01** (all 14 arms, 22 Dec 2026, `judge-v2` unchanged; judge spend $0.19). Every grade is one call to one judge model (`claude-opus-5-5`). I read rationales for the rows in sections 4 to 6 and found them consistent with the answers' opening text; I did not check answers against primary sources.
- **Judge quality on this run is unmeasured.** The report found no overlap between `labels/human.csv` and these records. The only kappa (0.53 blind on 25 dev items, 0.72 with incorrect and not_attempted merged) is from `docs/METHOD.md`.
- **One run, no repeats.** Run-to-run variance is unknown (`docs/METHOD.md`). credit-08 shows a grade flip between two calls with identical settings.
- **Latency is at concurrency 4, not 1**, on one machine, successful attempts only, retries not timed. Treat latency ranks as rough.
- **Raw vendor responses were not opened** (by instruction). So: whether `sourcedAnswer` and `searchResults` retrieved the same pages, why domain-filtered searches came back thin, and how much text each vendor returned are all unverified.
- **Prices:** `config/pricing.json` says Linkup and Perplexity entries were confirmed on 21 Dec 2026 and **Parallel and Serper still carry `verify=true`**. I did not open any pricing page. Cost ranks involving Parallel or Serper depend on unconfirmed list prices.
- **Cause categories in section 4 are my reading**, with one label per row; several rows could carry two (tech-04 is both stale and a false "none found").
- **Segments are small** (n of 4 to 16 by type or team, 21 to 25 by freshness). Every per-type statement is directional. The fast-row finding is post hoc.
- **Exploratory pairs are unadjusted.** Only the 3 primary and 3 secondary comparisons in section 2 are registered.
- **Reference answers:** 27 run-day answers were researched on 22 Dec 2026 with Claude's web search; "none found" references (legal-05, risk-04) cannot be fully proven. I did not re-check any reference.
- **The 67 queries are not the fund's own**, are US and English only, and their mix by type is not the fund's real mix.
- **Not read:** `reports/head-of-eng-note.md`, `reports/user-guide.md`, `docs/DATASET.md`, `data/VERIFICATION.md`, `HARNESS.md`. Claims in those files were not cross-checked against this analysis.
- **No Parallel Task API arm** ran in Track B, though `docs/METHOD.md` lists one.
