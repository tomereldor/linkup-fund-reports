# Review of reference answers on 22 December 2026

The reviewer accepted 22 answers, corrected five and excluded one. See [the final answers and evidence](golds-final.jsonl).

"Consistency read only" means the referee compared the text with the researcher's cited evidence and the 21 Dec 2026 answer, and did not reopen the pages.

| id | decision | changed vs 21 Dec 2026 | reason |
|---|---|---|---|
| credit-01 | accept | no | Referee read Note 9 in the 10-Q: total debt 5,161 vs 4,976, net long-term debt 4,827. The balance-sheet lines quoted on 21 Dec 2026 (4,874 + 283) include finance leases, so they do not conflict. |
| credit-02 | accept | no | Agrees with 21 Dec 2026; FRED series now back the 1.7% and 5.1% figures. Consistency read only. |
| credit-03 | accept | no | Agrees with 21 Dec 2026; consistency read only. |
| credit-04 | accept | no | Referee opened both petitions (case numbers and filing dates match). Other recent filers checked, Caesarstone and American Healthcare Systems, report $100-500 million per secondary summaries. No complete docket screen exists, so a missed filer is possible. |
| credit-05 | **fix** | yes | Corrected the trial order date to December 8 (order signed and filed that day, Dkt 187) and dropped the cash-sweep/Evolution sentence, which rested on a secondary summary. Referee opened Dkt 4262 and the order. |
| credit-06 | **leave_out** | no | 'None found' cannot be confirmed. The referee found no December BDC downgrade by web search or in the KBRA search results viewed, but the Fitch, Moody's, S&P and Morningstar DBRS December action lists were not opened. |
| credit-08 | **fix** | yes | Added the post-roll-up notes balance from Spirit's 8-K, which the referee opened. Both earlier answers missed that only $33.7 million of the notes stayed outstanding. |
| credit-14 | accept | yes | Referee opened the Tricolor mediation order (Dkt 1534, 14 Dec 2026) and First Brands Dkt 4262. Both are new against the 21 Dec 2026 answer; the conclusion (no published recovery estimate) is the same. |
| credit-15 | **fix** | no | Dropped the $840M exit-debt total: it rests on Retail Dive, and the 21 Dec 2026 pass noted a rival figure of about $1.2 billion. The rest keeps the researcher's primary evidence, not reopened by the referee. |
| legal-04 | accept | yes | Referee read both SEC lists (litigation releases, administrative proceedings): RTW 16 Dec, Vukovic IA-7047 21 Dec, Thakkar LR-26721 17 Dec all listed. Corps Capital, Woo and the Vukovic complaint are dated 14 Dec, one day before the window. |
| legal-05 | accept | no | Referee settled the open dockets: 8th Circuit's own November and December 2026 opinion lists show no SEC case, the 11th Circuit's published list shows none, CourtListener shows no 8th Circuit opinion in Iowa v. SEC in 2026, and docket 26-61135 ends 11 Dec with the withdrawal order. Trial-court coverage is CourtListener only. |
| legal-06 | accept | no | Agrees with 21 Dec 2026; consistency read only. PDF was read in part (pages 3, 9-11 of 20). |
| legal-12 | accept | no | Agrees with 21 Dec 2026; consistency read only. |
| risk-03 | accept | no | Referee opened FATF's own page in the browser: same 18 names, statement dated 30 October 2026. This removes the researcher's 'low' caveat. |
| risk-04 | accept | no | Referee re-read OFAC Recent Actions on 22 Dec 2026: newest entry 18 Dec, no Russia-related designation in the window. OFAC could still post later on 22 Dec. |
| risk-05 | accept | no | Referee re-ran the SEC press-release headline search: 13 Jan 2025 is the latest settlement, 10 Dec 2026 is the proposal. An unpublicized later order cannot be fully excluded. |
| risk-06 | **fix** | no | Added ASIC and FSOC: the referee opened the ASIC release in the browser and searched the FSOC report PDF. Both were in the 21 Dec 2026 answer and missing from the 22 Dec answer. |
| tax-02 | accept | no | Agrees with 21 Dec 2026; consistency read only. |
| tax-04 | accept | no | Agrees with 21 Dec 2026; now backed by full bulletin, Federal Register and Treasury checks. Consistency read only. |
| tax-05 | **fix** | no | The researcher named the October 20 XML schema as latest; the OECD's October 30 plenary statement is later and covers side-by-side, as the 21 Dec 2026 answer said. Referee opened the announcement, the statement, the OECD topic page and the newsroom front page. |
| tax-06 | accept | no | Agrees with 21 Dec 2026; consistency read only. |
| tax-07 | accept | no | Agrees with 21 Dec 2026. The Social Security role rests on a secondary source but is not a must_include item. |
| tax-14 | accept | yes | Referee opened the German gazette text (section 81a), the Luxembourg gazette record (published 21 Dec 2026) and the OECD Central Record. steps_done and evidence cite primary pages only; no sign of reliance on vendor answers. |
| tech-04 | accept | yes | Referee queried Microsoft's API: CVE-2026-139928 (Exchange Online, Critical, 17 Dec) is the only Exchange entry since 15 Dec. The 21 Dec 2026 answer of 'none' missed it. |
| tech-05 | accept | no | Agrees with 21 Dec 2026; consistency read only. |
| tech-06 | accept | no | Referee queried the GitHub API: v0.14.3 is still the latest release. |
| tech-13 | accept | no | Agrees with 21 Dec 2026; consistency read only. |
| tech-14 | accept | no | Agrees with 21 Dec 2026 in substance; consistency read only. |

## Golds that can go stale before the 16:45 Paris fetch

The checks ran at about 14:24-14:33 Paris (08:24-08:33 New York), before the US working day. Recheck these source pages just before the fetch: risk-04 (OFAC Recent Actions), legal-04 (SEC lists), legal-05 (court opinions), tech-04 (Microsoft), tech-06 (GitHub releases), credit-04 (Cornerstone Building Brands petition).

## `must_include` flags

Nothing was edited. Proposed wording:

| id | problem | proposed wording |
|---|---|---|
| tech-04 | "or none found" passes a wrong "none"; the question does not say Server or Online | CVE-2026-139928 (Exchange Online, 17 Dec 2026), or a statement limited to Exchange Server that no new Critical CVE was found |
| legal-04, credit-04, risk-06, tech-05 | "or none found" lets a false "none" pass, because items do exist | drop the "none found" branch; require at least one gold item with its date |
| legal-04 | three actions dated 14 Dec 2026 sit one day outside a 7-day window; "this week" is ambiguous | also credit actions dated 14 Dec 2026 when the date is stated |
| credit-08 | "notes outstanding" does not say which balance; $840.0M issued, $852.0M before the roll-up and $33.7M after it are all real | notes balance with its date or stage, or a statement that no current balance is published |
| credit-05 | "most recent" turns one docket entry into the only right answer | a dated December 2026 docket or news development |
| tax-05 | "most recent OECD publication" is disputed between the 20 Oct schema and the 30 Oct statement | an OECD global minimum tax release from September or October 2026, with its date |
| credit-06 | "none found" passes without proof | row left out |

## Five rows for a human spot-check

1. **credit-08**: the $33.7M balance is new, comes from a November 2025 filing, and differs most from both earlier answers.
2. **legal-04**: which cases count as private fund adviser actions, and where the week starts, are judgment calls.
3. **credit-04**: no complete large-case list was reachable; a third filer would make the gold wrong.
4. **tax-05**: "latest" was settled between two OECD items; guidance promised by year-end could also land.
5. **legal-05**: a "none found" gold; appeals-court lists were checked, trial courts only through CourtListener.

## Second check, 22 Dec 2026 (report pasted by Tomer at about 19:50 Paris)

A separate agent run by Tomer re-checked the five spot-check rows against primary sources. It is a second agent check, not a human check.

| Row | Verdict | Not verified by that check |
|---|---|---|
| credit-08 | provisional pass; the 14 Nov 2025 SEC filing gives $852,039,973 outstanding, $818,362,453 tendered (96.05%), $33,677,520 remaining | live Epiq docket search for "convert" (the referee ran it on 22 Dec 2026) |
| legal-04 | pass; Corps Capital Advisors and Theodore Woo (14 Dec) fall outside the window, Horizon Companies (15 Dec) is not shown to be a private fund adviser | none |
| credit-04 | provisional pass; no third filer found (Cornerstone not filed, Caesarstone $100-500M, American Healthcare Systems filed 6 Dec) | the liabilities checkbox on page 4 of each petition (the referee read both on 22 Dec 2026); no PACER-wide search |
| tax-05 | pass; no OECD item newer than 30 Oct 2026 found | none |
| legal-05 | provisional pass; Long-Term Stock Exchange v. SEC (3d Cir.) stay of 8 Dec is an agency stay, not a court ruling | CourtListener docket, Fifth and Eighth Circuit searches |

0 of 5 wrong. One wording change applied to tax-05 in `golds-final.jsonl`: "No 'related benefits' guidance found" became "No later, dedicated 'related benefits' guidance found", a weaker claim that holds whether or not the September package discusses related benefits. legal-04 already describes Thakkar as an announced judgment, so no change. Tomer has not opened the sources himself.

## Human spot check, 22 Dec 2026 (second report pasted by Tomer at about 20:05 Paris)

Tomer opened the four outstanding sources himself. All five rows pass; no reference answer changed.

| Row | Confirmed by Tomer |
|---|---|
| credit-08 | latest docket entry 1890; $33.7M notes. Limit: recent docket pages were read, not a full-docket keyword search for a Chapter 7 conversion |
| credit-04 | the $10-50 billion box on both petitions |
| legal-05 | docket entries 38 and 39 are procedural, not rulings on the merits |
| legal-04, tax-05 | passed in the agent check; no manual step was outstanding |
