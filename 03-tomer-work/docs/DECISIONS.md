# Decisions

How to use: work proceeds on the **default**. To change one, tell the orchestrator the number and the option ("D3: B"). Rows are open to change until the `eval-freeze` tag. Odds are judgment.

## Needs Tomer (work stops at this point)

| # | What | Blocks | Status |
|---|---|---|---|
| T1 | Run `git -C ~/Code/linkup-fund-eval init` | Code review, freeze tag | done 21 Dec 2026 (no commit yet) |
| T2 | Parallel key (ask Linkup, as the brief says) and Serper key into `.env` | Smoke tests, full run | open |
| T3 | Deadline | How much of the plan fits | **22 Dec 2026, evening** (Tomer, 22 Dec 2026) |
| T4 | Blind-grade 25 answers | Grader check, freeze | sheet in preparation |
| T5 | Yes to the freeze and the spend | Full run | later |

## Running on a default (flip any time before the freeze)

| # | Question | Default | Alternative | Why the default |
|---|---|---|---|---|
| D1 | Test the per-query-type settings? | **A: routed arms for all three vendors**, ~$11 | B: Linkup only, ~$4. C: untested advice, $0 | Deliverable 3 needs evidence. Routing only Linkup would look rigged |
| D2 | What if most questions are too easy? | **A: keep all 80, tag those answerable from memory, report the rest as a second view** | B: replace up to 20 with harder ones | Default changed 21 Dec 2026: replacing questions Claude knows would penalise the Claude arm. A tie stays likely (~55%), so the note must work with one |
| D3 | Which measure leads? | **A: false-claim rate, then accuracy, then official-source share** | B: accuracy first | The fund acts on answers; a wrong one costs more than a missing one |
| D4 | Keep Claude native search and Serper as rivals? | **A: yes** | B: only the three named vendors, saves ~$9 | The Head of Engineering compares against Claude; the fund uses Serper |
| D5 | Repeat runs to measure luck? | **A: none** | B: 20 questions, twice more, 4 arms, ~$6 | Default changed 21 Dec 2026: first thing the plan critique would cut |
| D6 | Answering and grading models | **A: `claude-sonnet-5-5` answers, `claude-opus-5-5` grades** | B: grader from another lab | Already working. The Claude arm shares a maker with the grader, so the report discloses it |
| D7 | Human graders | **A: Tomer alone, 25 answers** | B: add a second person | Two is better practice; one is realistic. `docs/METHOD.md` now says one |
| D8 | Test Parallel's Task API too? | **A: no, Search API only** | B: yes, ~$5 | Search is the like-for-like product; Task is slow research |

## Decided and logged

| Date | Decision | Undo |
|---|---|---|
| 21 Dec 2026 | Re-check all 80 reference answers, not only the unverified ones, because the 10-query sample exposed errors in 3 | Restore `data/gold-check/queries.before-recheck.jsonl` |
| 21 Dec 2026 | Researchers answer blind to the existing answers | none needed |
| 22 Dec 2026 | **Deadline is 22 Dec 2026, evening.** Tomer: "Oh it's today. needs to be run now and worked on today and send by this evening." Schedule: `docs/MASTERPLAN.md` section 0 | none |
| 22 Dec 2026 | Tomer said yes in chat to the first local git commit and to about $0.22 of calibration calls (no-search on 10 dev rows, judging 7 planted answers). **Not yet approved: the freeze and the ~$48 run** | `git reset`; spend cannot be undone |
| 22 Dec 2026 | Tomer accepted the defaults: issue 03 (the line "Today is <run date>." in front of the question for every Track B vendor), issue 05 (run-day golds committed before the fetch), issue 06 (tax-13 and tax-15 out of scoring), D1-D8 as listed, false-claim rate on the 3 registered pairs as a secondary test family. D5 stays at none because the deadline is the same day | flip before the `eval-freeze` tag |
| 22 Dec 2026 | Deliverable shape: deck plus 2-page note plus private repo, frozen run shared as a zip. Push and send still need Tomer's yes on the day | none |
| 22 Dec 2026 | C1 run by the orchestrator: no-search arm on the 10 dev rows into `runs/2026-12-21` (10 rows, 0 errors, $0.148 with the judge; inside the approved $0.22). Backups: `runs/2026-12-21/run_meta.sample.json`, `runs/2026-12-21/records.before-nosearch.jsonl` | restore the two backups; spend cannot be undone |
| 22 Dec 2026 | Steps-only export for the gold researchers written by a one-off script, not a builder ticket: `data/run-day/steps-<team>.jsonl` holds `id`, `query`, `query_type`, `freshness`, `must_include`, `run_day_check`. All 28 `verify_at_run` rows are in, legal-12 included (its gold dates from 21 Dec 2026). Limit: some `run_day_check` texts hint at the 21 Dec 2026 answer | delete `data/run-day/` |
| 22 Dec 2026 | Harness commands that need keys run outside the agent sandbox, because the sandbox hides `.env` from the harness too. The agent still never reads `.env`; the key check prints set or missing only | none needed |
| 22 Dec 2026 | Builder order fixed: issues 03, 06, 07, 01, 04, 08(c), 09 (`scripts/check_blind.py`), then 10 (`scripts/check_no_gold_in_src.py`) if time. Prompt: `.scratch/harness-review-2026-12-21/implement-prompt.md` | edit the prompt before Tomer pastes it |
| 22 Dec 2026 | Tomer: the orchestrator runs the builder as an in-session Sonnet subagent; Tomer does not type `/implement`. Started about 14:15 Paris with the prompt in `.scratch/harness-review-2026-12-21/implement-prompt.md` | `git reset` to `c70270b` |
| 22 Dec 2026 | Tomer: keep Serper. Drop it only if signup needs a card or takes over 5 minutes, and log the drop in `docs/DECISIONS.md` before the `eval-freeze` tag | none |
| 22 Dec 2026 | Default and flag (orchestrator, from the Opus code review): a judge reply that cannot be parsed is graded `judge_error`, outside every rate, instead of `incorrect`; an empty answerer reply is a `harness_error`. Tickets 11 and 12. Reason: a failure of the judge or answerer must not raise a vendor's false-claim rate | revert the two commits before the `eval-freeze` tag |
| 22 Dec 2026 | Tomer: apply all 8 `must_include` rewordings from `data/run-day/REFEREE.md` before the freeze; log in `data/VERIFICATION.md`. Tomer also confirmed the Parallel and Serper keys (harness check: both set) and told the orchestrator to keep working in the 14:04 session, with no fresh C2 session for now | `cp data/gold-check/queries.before-must-include-2026-12-22.jsonl data/queries.jsonl` |
| 22 Dec 2026 18:25 | Label words to grades | Tomer graded all 25 label rows in free words in `labels/sheet.as-typed-by-tomer.csv` (r17 to r25 added at 18:19). One fixed mapping, stated to Tomer before any agreement number was computed: Great, Good, Very good = correct; Medium, Underperforming = incomplete; Medium - mistake = incorrect; Bad = incorrect. The 5 "Bad" rows (r03, r13, r16, r21, r22) were not split into incorrect and not_attempted by Tomer, so kappa is also reported with incorrect and not_attempted merged. The earlier `labels/sheet.csv` with 9 agent grades is kept as `labels/sheet.with-agent-grades-2026-12-22.csv` and is not used. |
| 22 Dec 2026 19:00 | Judge kept after missed kappa target | Four-grade kappa 0.53 against the 0.7 target (merged incorrect+not_attempted: 0.72). Tomer reviewed the 5 non-planted disagreements unblinded and sided with the judge on all 5. Judge prompt stays `judge-v2`; METHOD.md reports the blind 0.53 as a missed target with the disagreement list. |
