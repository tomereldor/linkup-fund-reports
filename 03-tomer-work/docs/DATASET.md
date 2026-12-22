# Dataset design

I wrote 80 questions for a hypothetical New York credit and multi-strategy fund with about 200 employees. Each line in `data/queries.jsonl` contains one question. The design below describes the plan. Three questions lacked verified references and stayed out of the final scores.

## Coverage

| Team | official_source | fresh_news | entity_lookup | regulatory | multi_hop | Total |
|---|---|---|---|---|---|---|
| Tech | 3 | 3 | 3 | 3 | 3 | 15 |
| Legal | 3 | 3 | 3 | 3 | 3 | 15 |
| Tax | 3 | 3 | 3 | 3 | 3 | 15 |
| Risk & Compliance | 3 | 3 | 3 | 3 | 3 | 15 |
| Credit / Distressed | 3 | 3 | 3 | 3 | 3 | 15 |
| HR | 1 | 0 | 1 | 3 | 0 | 5 |
| **Total** | 16 | 15 | 16 | 18 | 15 | **80** |

Teams follow the fund's rollout order (Tech, then Legal, Tax, Risk & Compliance, HR, then investment teams). Credit / Distressed is included early because it is where ROI is decided.

## Query types

| Type | What it tests | Example |
|---|---|---|
| `official_source` | Does the API reach the primary source (regulator, court, issuer filing) instead of a blog? | "SEC marketing rule citation" |
| `fresh_news` | Recency: last 7-30 days | "new OFAC Russia designations this week" |
| `entity_lookup` | One fact about a named entity: person, company, case, identifier | "who is the current SEC chair" |
| `regulatory` | Rule content, deadlines, status after litigation | "Reg S-P amendment compliance dates" |
| `multi_hop` | Needs 2+ sources joined | "which Gensler-era rules were vacated or withdrawn" |

## Freshness classes (after FreshQA)

- `static`: the answer will not change (court holdings, enacted dates).
- `slow`: changes over months or years (office holders, rates set annually).
- `fast`: changes within days or weeks (news, sanctions, latest filings).

## Fields

| Field | Meaning |
|---|---|
| `id` | `team-NN` |
| `team` | tech · legal · tax · risk · credit · hr |
| `query_type` | see table above |
| `freshness` | static · slow · fast |
| `query` | Typed the way a user would, sometimes terse |
| `gold_answer` | Short reference answer, or `null` when it must be checked on the run date |
| `must_include` | Facts the question asks for. All must be present for `correct`. Never a source requirement |
| `nice_to_include` | Useful context the question did not ask for. Reported as completeness, never changes the grade |
| `gold_sources` | Authoritative domains or URLs that should back the answer |
| `as_of` | Date the gold was written |
| `gold_status` | `draft` = written from memory, **must be hand-verified before the run** · `verify_at_run` = fast-changing, grader checks the source on the run date · `verified` = checked by an agent against the source listed in `data/VERIFICATION.md`; not a human check unless that file says so |
| `trap` | Optional. Why the query is hard (false premise, no public answer, conflicting sources) |

## Gold policy

- **No gold ships unverified.** Every `draft` row is checked against `gold_sources` and flipped to `verified`, or fixed.
- `fast` rows have no fixed gold. On run day, one pass, spot-checked by Tomer, records the true answer from the primary source, so every vendor is graded against the same snapshot.
- **Trap rows** test calibration. A fund prefers "I couldn't find this" to a confident wrong answer, so the "not attempted" grade must not score the same as "incorrect".

## Known limits

- 80 queries give wide confidence intervals: about ±10 points on a single vendor's accuracy. Report per-segment results as directional and compare vendors on the **same** queries (paired), not as absolute rates.
- Queries were written by one person who is not a fund employee. Ask the fund for 10-20 real queries from their Serper logs and add them as a held-out set.
