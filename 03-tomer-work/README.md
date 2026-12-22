# Tomer’s evaluation work

One run on 22 December 2026 covered 80 authored questions across six teams and 14 configurations. Ten development questions and three questions without verified references leave 67 scored test questions per configuration.

| Review | Files |
|---|---|
| Questions and references | [80 questions](data/queries.jsonl) · [Design](docs/DATASET.md) · [Verification](data/VERIFICATION.md) |
| Grading and fairness | [Method and disclosures](docs/METHOD.md) · [Decisions](docs/DECISIONS.md) |
| Implementation | [Search adapters and scoring](src/fundeval/) · [Configuration](config/) · [Scripts](scripts/) · [Tests](tests/) |
| Evidence | [Analysis](reports/ANALYSIS.md) · [Summary](reports/summary.csv) · [1,120 grades and metrics](reports/results.csv) |

## Run locally

From the repository root, use Python 3.12 and run

```bash
cd 03-tomer-work
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make dry-run
```

The dry run uses mock providers. It exercises the pipeline without vendor credentials. The paid evaluation requires separate credentials and incurs charges.

## What this snapshot reproduces

Use the CSV files to audit the reported counts. The public export omits answer text, judge rationales and citation URLs from the bulk CSV. Selected full answers appear in the client report.

The report builders use the original private run cache. The user guide source is in [01-client](../01-client/user-guide.md). The working notes reference the original run folders, earlier drafts, labeling files and freeze history. Those are outside this snapshot. The final client and engineering deliverables are in the two sibling folders.

One post-freeze clarification affected Carvana. The [method](docs/METHOD.md) gives both results. A single human reviewer and the judge agreed on 72% of 25 development answers. No human checked the full scored set.
