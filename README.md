# Web search for an investment fund’s AI assistant

**Tomer Eldor · Linkup Founding Forward Deployed Engineer take-home · 22 December 2026**

[Open the interactive client report](https://tomereldor.github.io/linkup-fund-reports/01-client/)　 ·　 [Read the engineering brief](https://tomereldor.github.io/linkup-fund-reports/02-linkup/)　 ·　 [User guide](https://tomereldor.github.io/linkup-fund-reports/01-client/user-guide.pdf)

I’d start with a three-week trial of Linkup standard in the fund’s existing assistant. Ask engineers to repeat a software comparison and record what they still have to look up.

| Folder | What’s inside |
|---|---|
| [01 · Client deliverables](01-client/) | Executive report, interactive cost and workload estimates, one-page employee guide. [Download client ZIP](https://tomereldor.github.io/linkup-fund-reports/01-client/fund-client.zip) |
| [02 · Linkup product and engineering](02-linkup/) | All nine misses, a retrieval trace, experiments and a provider-agnostic gateway proposal. [Download engineering ZIP](https://tomereldor.github.io/linkup-fund-reports/02-linkup/linkup-internal.zip) |
| [03 · Tomer’s evaluation work](03-tomer-work/) | [Dataset](03-tomer-work/data/queries.jsonl), [method](03-tomer-work/docs/METHOD.md), [Python harness](03-tomer-work/src/fundeval/), [tests](03-tomer-work/tests/) and [results](03-tomer-work/reports/ANALYSIS.md) |

## What the benchmark showed

The same model answered **58 of 67** questions correctly with Linkup standard and **38** with Serper. Linkup retained all 38 correct answers and added 20. The paired 95% interval for the gain was 19 to 40 percentage points.

Parallel basic scored 62 and Perplexity Search scored 60. The planned tests found no clear difference between Linkup and either rival. All nine Linkup misses were on questions about fast-changing facts. The trial should test how often those questions occur at the fund.

Both reports are public. The [evaluation notes](03-tomer-work/) explain which results you can reproduce from these files.

[Explore the 67 questions and provider answers](https://tomereldor.github.io/linkup-fund-reports/answers.html#risk-06). Select a question, then open a provider to see its answer and grade.
