# How the evaluation runs

The harness sends the same 80 questions from `data/queries.jsonl` to each configuration. In Track A, one model writes answers from search results. In Track B, each service writes its own answer. Use `make dry-run` to try the workflow with mock providers.

```
query ──► provider ──► raw JSON (cached) ──► normalize ──► Result[]  ──► fixed answerer ──► answer ─┐
                                                   (Track A only)    claude-sonnet-5-5              ├─► blind judge ──► records.jsonl ──► report
          vendor answer product ──► raw JSON (cached) ──► (text, cited URLs) ── (Track B) ─────────┘   claude-opus-5-5
```

Routed arms put one step before the provider: `query text + run date ──► router (cached once per query) ──► {effort, since_days, domains} ──► each vendor's own settings`.

## Commands

| Command | What it does | Cost |
|---|---|---|
| `make venv` | creates `.venv`, installs `requirements.txt` | free |
| `make test` | pytest (fingerprints of paid responses, normalization, cost math, builders, router, judge parsing, statistics, report, labels, dry run end to end) | free |
| `make dry-run` | every default arm plus the mocks, with vendor calls, router, answerer and judge faked, and a faked latency pass → `runs/dry-run-<date>/report/results.html`. Refuses a folder that holds paid responses | free, no keys |
| `make smoke PROVIDERS=linkup-standard,serper` | 2 real queries per provider, mock answerer/judge. **Run this first**: it checks every request/response shape | cents |
| `make eval PROVIDERS=all` | real run; default `all` (both tracks). Also `A`, `B`, or a comma list; sets and names mix (`A,sonar-pro`). Writes `runs/<date>/` and `reports/results.{csv,html}` and `reports/summary.csv` | see below |
| `make latency PROVIDERS=A` | vendor calls only, **one at a time**, cached in `runs/<date>/latency/` apart from the eval. No answerer or judge. Run it after `make eval`: routed arms reuse its router output, and call the router if there is none | **paid**: repeats every retrieval call, and Track B answers too if listed |
| `make report RUN_DIR=runs/2026-12-22` | rebuild the report from cache | free |
| `.venv/bin/python scripts/make_label_sheet.py --run-dir runs/2026-12-22` | blind `labels/sheet.csv` + separate `labels/key.csv`. Flags: `--n 25`, `--seed`, `--extra planted.jsonl`, `--out-dir` | free |
| `.venv/bin/python scripts/check_blind.py` | fails if `labels/sheet.csv` (or `--sheet`) has a provider, grade or cost column, a filled `human_grade`, or an answer with a vendor name, address or `[n]` marker. Prints counts and row ids only | free |
| `.venv/bin/python scripts/check_no_gold_in_src.py` | fails if 40 or more consecutive characters (`--min-chars`) of a reference answer appear in a file under `src/` or `tests/`; a shorter reference answer is not checked, and the count of those is printed. Prints path and query id only | free |
| `.venv/bin/python scripts/run_eval.py --planted data/label-plants/planted-dev.jsonl --run-dir runs/2026-12-21` | judge the planted answers into `<run>/planted.jsonl` so they enter κ | paid: 7 judge calls, about $0.07 |
| `.venv/bin/python scripts/import_labels.py` | filled sheet + key → `labels/human.csv` | free |

`PROVIDER=mock` in the environment is the same as `--dry-run`. Other flags (`scripts/run_eval.py --help`): `--ids`, `--limit`, `--recency-days N`, `--max-results`, `--force` (ignore cache), `--mock-llm`, `--latency`, `--dry-run`. `scripts/report.py` also takes `--labels` and `--queries`.

## Providers

| Name | Track | Call |
|---|---|---|
| `linkup-fast` / `-standard` / `-deep` | A | `POST api.linkup.so/v1/search`, `outputType=searchResults`, `depth`, `maxResults` |
| `perplexity-search` | A | `POST api.perplexity.ai/search`, `max_results` |
| `parallel-fast` / `-basic` / `-advanced` | A | `POST api.parallel.ai/v1/search`, `objective` + 1-2 keyword `search_queries`, `mode`, `advanced_settings` |
| `serper` | A | `POST google.serper.dev/search` (the fund's baseline); organic results only |
| `no-search` | A | no retrieval call. The same answerer answers from memory under its own prompt (`answer-nosearch-v1`), which allows "I don't know" |
| `linkup-routed` / `perplexity-routed` / `parallel-routed` | A | the vendor's search call with settings picked by the router (section "Router") |
| `linkup-answer-standard` / `-deep` | B | Linkup `outputType=sourcedAnswer`, `includeInlineCitations=true` |
| `sonar-pro` | B | Perplexity answer product. **Sonar Chat Completions ended 2026-09-27** (Perplexity migration docs); default is the Agent API `POST /v1/agent` with `effort=fast` (Perplexity's mapping for sonar-pro). `PERPLEXITY_ANSWER_API=chat` uses the legacy shape |
| `parallel-task-base` / `-core` | B | `POST /v1/tasks/runs` then blocking `GET /v1/tasks/runs/{id}/result` |
| `claude-websearch` | B | Messages API + `web_search_20250305` server tool, `max_uses=5`, handles `pause_turn` |
| `mock`, `mock-noisy`, `mock-e2e` | A, A, B | deterministic fakes for dry runs; `mock-noisy` cites blogs, so the report must rank it below `mock` |

Default sets: `A` = linkup ×3, perplexity-search, parallel-basic, serper, no-search, the three routed arms. `B` = linkup-answer ×2, sonar-pro, parallel-task ×2, claude-websearch. Providers without a key are skipped with a warning.

## Router

`src/fundeval/router.py`, version `router-v1`, on `router_model` (claude-sonnet-5-5, the answerer's model) at low effort.

- `route_query` takes the question text and the run date, never the query object, so labels and reference answers cannot leak into it.
- Output is validated strictly. Bad output falls back to `{standard, null, []}` with `router_fallback: true`. A failed router API call is a `harness_error` row for each routed arm, makes no vendor call, and is retried on the next run.
- One call per query, stored in `runs/<date>/router/`. **Each routed row carries its full cost and time**, as in production, so three routed arms report three times what the router really cost.

| Intent | Linkup | Perplexity Search | Parallel Search |
|---|---|---|---|
| `quick` / `standard` / `deep` | `depth` fast / standard / deep | `search_type=fast` / default / **no deeper mode: dropped** | `mode` fast / basic / advanced |
| `since_days` | `fromDate`, `toDate` | `search_after_date_filter` | `source_policy.after_date` |
| `domains` (hard filter) | `includeDomains` | `search_domain_filter` | `source_policy.include_domains` |

What a vendor could not take is in `router_dropped` on the row. Linkup's docs say a date filter also excludes pages without a known date.

## Fairness rules built into the code

- **One answerer, one prompt** for all Track A providers (`src/fundeval/answer.py`, version `answer-v1`). It sees numbered results only, never the provider name.
- **Same budget per provider**: `MAX_RESULTS` (10) and `CONTENT_CHARS` (4,000 per result) apply to every Track A provider. Judgment call: a cap of 4,000 keeps long-content providers from flooding the answerer while leaving room above Serper's ~200-char snippets. Snippet length is a real product difference and stays visible.
- **No answer-key leakage**: `gold_sources` are never sent as `includeDomains` / `search_domain_filter` / `source_policy`. They are only used to score source quality afterwards. Routed arms may set a domain filter, but only from the question text.
- **No query rewriting**: Parallel needs short keyword queries; they are derived from the query text by a fixed stopword rule (`keyword_queries`), not by an LLM.
- **Date filters are opt-in and symmetric**: `--recency-days N` maps to Linkup `fromDate/toDate`, Perplexity `search_after_date_filter` (MM/DD/YYYY), Parallel `source_policy.after_date`, Serper `tbs=qdr:d|w|m|y`. The Claude web search tool has no date filter, so Track B is never date-filtered.
- **Track B like for like**: no vendor is told which sources to use. Every vendor, Linkup included, gets the line `Today is <run date>.` in front of the question (request version `b-v3`). Perplexity, Parallel Task and Claude also get the same short instruction (`B_INSTRUCTIONS`); Linkup gets no instruction, because its request has no instruction field in this harness. Re-smoke Track B after this change: the dated request has not been sent live.
- **Cited means cited**: a Track B URL counts only when it is in the answer text or in a citation attached to it, never because it was searched or returned. With none, source quality reads "no citations", and the report shows the share of answers that have citations.
- **Blind judge** (`judge.py`, version `judge-v2`): sees question, gold, must_include, nice_to_include and answer text. Not the provider name or the cited-URL list. Links inside an answer can still hint at a vendor (rare).
- **Vendor errors count against the provider**: a failed vendor call is a row graded `error`, included in the accuracy denominator.
- **Our own failures do not**: a router or answerer failure is graded `harness_error` and a judge failure (API error, or an empty, truncated or non-JSON reply) `judge_error`. Such rows are left out of every rate, cost and paired comparison, counted per arm, listed in the report, not cached, and retried by a rerun.

## Grading

- `grade`: `correct` / `incomplete` / `incorrect` / `not_attempted`, **decided in code** (`judge.grade_from_checks`): the judge only reports per-fact hits, a quoted contradiction and whether the answer declined. Contradiction → incorrect; all `must_include` hit → correct; declined → not_attempted; else `incomplete` (misses a required fact, states nothing false). `nice_to_include` never changes the grade. Cached judge replies are re-parsed on load and older `records.jsonl` rows are remapped by the report, so a rule change needs no new judge call.
- **Wrong-answer rate** = incorrect / all. **Penalized score** = (correct - incorrect) / all. `error` rows stay in both denominators; `judge_error` and `harness_error` rows are in neither. Correct-given-attempted = correct / (correct + incorrect), as `docs/METHOD.md` defines it; `incomplete` is in neither.
- `freshness_ok`: judge's binary call against the run date and the query's freshness class.
- `source_quality`: share of distinct cited URLs on the authority list, **computed in code** (`scoring.py`): `config/authority_domains.json` (`.gov`, `.europa.eu`, sec.gov, finra.org, courts…) plus that query's `gold_sources`. Entries with a path (`github.com/open-webui/open-webui/releases`) only match under that path. Track A cited URLs come from the `[n]` markers in the answer.
- `needs_human`: true when `gold_answer` is null (graded on must_include only). A judge reply that cannot be parsed is not a grade: the row is `judge_error`, left out of every rate, counted in the report, not cached, and retried by a rerun. An unparseable cached reply is asked again.
- Judge vs human: put `labels/human.csv` (`provider,query_id,grade`) in place and the report adds agreement % and Cohen's κ. The sheet holds every answer not graded correct when they fit in `--n`, else an even spread over grades, then over providers and queries, with at least one no-search answer when the run has any. Rows without a reference answer are left out. Link addresses, `[n]` markers, bold marks and vendor names are removed from the answer text; a vendor name the question or reference mentions stays. Planted answers (`--extra`, lines of `{"query_id", "answer"}`) come on top of `--n` as provider `planted`. To count them in κ, judge them first: `scripts/run_eval.py --planted <file> --run-dir <run>` writes `<run>/planted.jsonl` (provider `planted`, one answer per query, never in `records.jsonl` or a vendor table), and the report adds those rows to judge vs human and shows how many were planted. The dev-row set is `data/label-plants/planted-dev.jsonl` (7 answers); its intended grades are in `data/label-plants/KEY-do-not-open-before-labelling.md`.

## Outputs

- `runs/<date>/<provider>/<id>.json`: raw vendor JSON + latency + usage + cost. `answers/` and `judge/` subfolders cache the LLM steps. Each file carries a fingerprint of the settings that produced it; a changed setting (model, prompt version, max_results, recency, router intent) re-runs only the affected step. Bump `TRACK_B_REQUEST_VERSION`, `NO_SEARCH_PROMPT_VERSION` or `ROUTER_PROMPT_VERSION` with any edit to those requests or prompts. When a changed request replaces a paid response, the old file stays as `<id>.<old fingerprint>.json`.
- `runs/<date>/records.jsonl`: one row per (provider, query). `run_meta.json`: settings and call stats.
- `runs/<date>/latency/latency.jsonl`: one row per (provider, query) from `make latency`.
- `reports/results.csv`: one row per answer, with `split` (dev/test, from `config/dev_ids.json`), `unresolved`, `from_memory` and `penalized` (+1, 0, -1). `reports/summary.csv`: every metric per arm and row set, then one `secondary: false-claim rate` row per registered comparison in the run (`compared_to`, `false_claim_diff`, `ci_low`, `ci_high`, `mcnemar_p`, `holm_p`).
- `reports/results.html`:
  - **Headline**: test rows only. Queries with no reference answer or a `draft` one (in the dataset now, or when they were judged) are left out of every table and counted as unresolved.
  - **Primary comparison**: `linkup-standard` vs `perplexity-search`, `parallel-basic`, `serper` on the same queries. Accuracy difference, bootstrap 95% CI (10,000 resamples), exact McNemar p, Holm-adjusted over the 3 registered comparisons; one missing from the run counts as p = 1.
  - **Secondary: false-claim rate**: incorrect / all on the primary comparison's pairs and test rows. Rate difference (negative favours Linkup), same bootstrap, exact McNemar p on incorrect vs not incorrect, Holm-adjusted over its own fixed family of 3.
  - **Exploratory**: every other Linkup arm vs rival in the same track, routed vs default, and Track A arms vs `serper`. Unadjusted.
  - **Search needed**: test rows the no-search arm did not get right. The others are listed as answerable from memory.
  - **All rows**: dev and test together, all comparisons exploratory.
  - **Search time** is the vendor call alone, from the latency pass when there is one, else from the eval run; the table names which. Total time (router + search + answerer) always comes from the eval run. Failed calls are left out of both.

$ per query = router cost (routed arms) + retrieval cost + answerer cost (Track A) or vendor cost (Track B). Judge cost is logged per row but excluded. Perplexity's Agent API reports its own `usage.cost.total_cost`; when present it replaces the table estimate.

## Expected cost of a full real run (estimate, from `config/pricing.json`)

| Item | 80 queries |
|---|---|
| Track A retrieval, 6 providers | ≈ $5.6 (linkup-deep $4 of it) |
| Track A answerer, 480 calls × ~6k in / ~0.5k out on Sonnet 5.5 | ≈ $8 |
| Track B, 6 providers | ≈ $10-20 (claude-websearch and parallel-task-core dominate; Sonar token use unknown) |
| Judge, 960 calls × ~1k in / ~0.3k out on Opus 5.5 | ≈ $10 |
| `no-search` and 3 routed arms, judge included (estimate from `docs/PLAN.md`) | ≈ $13 |
| **Total** | **≈ $50-60**; reruns from cache are free |

The first three rows cover the arms without `no-search` and the routed ones. `make latency` is extra: about the retrieval cost of the arms it is given.

## Open `# VERIFY` items

Run `make smoke PROVIDERS=<name>` per provider; each item below is closed when the smoke row shows `n_results > 0` (Track A) or non-empty answer + URLs (Track B).

| # | Where | Status 2026-12-21 (smoke run `runs/smoke-2026-12-21`, 16 calls, 0 errors, ≈ $0.42) |
|---|---|---|
| 1 | `normalize.from_linkup` | **Closed.** `publishedAt` (YYYY-MM-DD) is returned per result without date filters, on some results only (1/10 and 6/10 on the two smoke queries) |
| 2 | `providers.build_perplexity_search` | **Closed, no change.** Default snippets run 530-4,924 chars, so the harness's 4,000-char cap already binds; `max_tokens_per_page` stays unset. Result fields: `title, url, snippet, date, last_updated` |
| 3 | `providers.build_parallel_search` | **Blocked: no `PARALLEL_API_KEY`**. Covers `source_policy.include_domains` for `parallel-routed` too |
| 4 | `providers.build_serper` | **Blocked: no `SERPER_API_KEY`** |
| 5 | `providers.build_perplexity_answer` | **Closed.** Body `input` + `instructions` + `tools: [{"type":"web_search"}]` + `effort: "fast"` accepted (200, instructions echoed). Note: preset `fast@2026-11-11.0` ran model **`openai/gpt-6-luna`**, not a Sonar model; say so in the report |
| 6 | `normalize.answer_from_perplexity_agent` | **Fixed.** `output[]` = `search_results` items `{id, source, url, title, snippet, date, last_updated}` + `message` with `output_text`. `annotations` came back **empty**; citations are markdown links in the text. Old code then counted every searched URL as cited (10 and 20 URLs), inflating source quality. 1 of 22 answers (legal-15) instead leaked raw tokens (`citeturn1search1` in private-use characters); those are mapped to result ids and stripped so the judge stays blind. The 1-based mapping is inferred, not documented. 2026-12-22 (smoke, tax-01): a second form, `turn[N]`, appeared; it is mapped to the search result with `id` N, a reading inferred from that one response, not documented. Every private-use token and stray private-use character is stripped (a token that lost its closing U+E201 takes only its `cite` refs with it, never the answer text after it); a reference that matches no result, or two different URLs, is dropped. Now: annotations, else tokens and URLs in the text, else searched URLs. Test `test_perplexity_agent_cites_inline_links_not_all_searched` |
| 7 | `providers.build_parallel_task` | **Blocked: no `PARALLEL_API_KEY`** |
| 8 | `providers._parallel_task_call` | **Blocked: no `PARALLEL_API_KEY`** |
| 10 | `providers.build_linkup` + `normalize.answer_from_linkup` | **Open.** `includeInlineCitations=true` is documented to put `[1]`, `[2]` in the answer, matching `sources`. Not seen live: check that the markers appear and that `[n]` is the nth source, 1-based. If not, Linkup answers will show "no citations" |
| 11 | `providers.build_perplexity_search` | **Open.** `search_type=fast` ($1/1k) and `search_domain_filter` are documented, not yet sent live; used by `perplexity-routed` |
| 12 | `providers.build_linkup` | **Open.** `includeDomains` and `fromDate`/`toDate` not yet sent live; used by `linkup-routed` |
| 9 | `config/pricing.json` | **Partly closed.** Linkup (all 5) and Perplexity Search ($5/1k) confirmed in vendor docs. Sonar-pro uses the reported `usage.cost.total_cost`. Parallel and Serper still `verify: true` |

Also confirmed live: Linkup `searchResults` and `sourcedAnswer` (answer + `sources[{name,url,snippet}]`) at fast, standard, deep; `claude-websearch` on `claude-sonnet-5-5` (1 search per query, ≈ $0.047/query). Smoke latency p50: linkup-fast 1.1-2.4 s, perplexity-search 1.1-1.2 s, sonar-pro 1.7-3.0 s, linkup-answer-standard 4.2 s, claude-websearch 7.7-8.6 s, linkup-answer-deep 17-28 s.

Confirmed from Anthropic docs on 2026-12-21: Sonnet 5.5 $2/$10 and Opus 5.5 $4/$20 per MTok; web search $10/1k; `web_search_20250305` tool shape, `pause_turn`, citations; Sonnet 5.5 rejects forced tool use and `thinking: disabled` (the harness uses neither; it parses JSON from text).

## Environment notes

- Python 3.11+ (built with 3.12). The macOS system `python3` is 3.9 and too old.
- In a sandboxed shell that blocks reading `*.pem` inside the repo, pip and httpx cannot read the venv's certifi bundle. `make venv` falls back to `--cert /etc/ssl/cert.pem`; at runtime `config.ssl_verify()` falls back to the OS bundle, or set `SSL_CERT_FILE`.
- Keys load from `.env` (template `.env.example`). Real environment variables win.
