# Gold verification, 2026-12-21

Method: WebSearch restricted to primary domains (.gov, courts, issuer filings/newsroom, official docs). WebFetch was disabled, so evidence is what search results showed from those pages. Pre-edit backup: /private/tmp/claude-501/s/911713460626/scratchpad/queries.backup.jsonl (temporary).

## Summary

| Outcome | Count |
|---|---|
| draft → verified (as written or with minor precision edits) | 28 |
| draft → verified with a substantive correction | 3 (legal-13, legal-15, credit-10) |
| draft left draft | 2 (tech-02, tax-11) |
| verify_at_run → verified (snapshot as of 2026-12-21) | 11 |
| verify_at_run (static/slow) left as is | 8 |

## Rows touched

| id | status | correction | evidence |
|---|---|---|---|
| tech-01 | verify_at_run → verified |  | https://devguide.python.org/versions/ — supported: 3.11-3.13 security, 3.14-3.15 bugfix; 3.9 EOL 2025-10-31, 3.10 EOL 2026-10-01 (3.10.22 final) |
| tech-02 | draft (unchanged, see note) | | Type I = as of a date (AICPA-published discussion) and Type II adds operating effectiveness (aicpa-cima.com SOC pages) seen, but no AICPA source seen for the 'over a period, typically 3-12 months' part. Drop the 3-12 months claim or confirm in the AICPA SOC 2 Guide. |
| tech-07 | draft → verified |  | https://www.sec.gov/Archives/edgar/data/1640147/000164014724000033/snow-20240227.htm — 8-K: effective Feb 27, 2024 Ramaswamy succeeded Slootman as CEO; 2026 filings still list him as CEO |
| tech-08 | verify_at_run → verified |  | https://www.databricks.com/company/newsroom/press-releases/databricks-surpasses-8-billion-revenue-run-rate-growing-70-year — Dec 16, 2026: $4B strategic round at $236B valuation; releases say 'Headquartered in San Francisco' |
| tech-09 | draft → verified |  | https://www.llama.com/llama4/license/ and https://www.llama.com/llama3/license/ — Community License: >700M MAU in prior month must request license from Meta; Acceptable Use Policy incorporated by reference |
| tech-10 | draft → verified |  | https://www.esma.europa.eu/esmas-activities/digital-finance-and-innovation/digital-operational-resilience-act-dora — applies from 17 January 2025; https://eur-lex.europa.eu/eli/reg/2022/2554/oj/eng Art. 28(3) register of information, Art. 30 contractual provisions |
| tech-11 | draft → verified |  | https://www.sec.gov/files/rules/final/2023/33-11216.pdf — Item 1.05 Form 8-K due within four business days after the registrant determines the incident is material |
| tech-12 | draft → verified |  | https://www.dfs.ny.gov/industry-guidance/cybersecurity/multifactor-authentication — from Nov 1, 2025 MFA required for any individual accessing any information system (500.12), limited exemption for 500.19(a) entities |
| tech-15 | draft → verified |  | https://sec.okta.com/articles/2023/11/unauthorized-access-oktas-support-case-management-system-root-cause/ — Sept 28-Oct 17, 2023 access to support files of 134 customers incl. HAR files; Nov 29 update: report of all support-system users exfiltrated. https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion — UNC5537 used stolen customer credentials on accounts without MFA; no evidence Snowflake's own environment breached |
| legal-01 | draft → verified |  | https://www.ca5.uscourts.gov/opinions/pub/23/23-60471CV0.pdf — No. 23-60471, opinion June 5, 2024 vacating the Final Rule; https://www.sec.gov/announcement-regarding-private-fund-advisers-rules confirms vacatur |
| legal-02 | draft → verified |  | https://www.ecfr.gov/current/title-17/chapter-II/part-275/section-275.206(4)-1 — 17 CFR 275.206(4)-1 'Investment adviser marketing' |
| legal-03 | draft → verified |  | https://www.courtlistener.com/docket/19857399/securities-and-exchange-commission-v-ripple-labs-inc/ — SEC v. Ripple Labs Inc., 1:20-cv-10832 (S.D.N.Y., Judge Torres) |
| legal-07 | draft → verified |  | https://www.sec.gov/newsroom/press-releases/2025-68 — Paul S. Atkins sworn in as 34th SEC Chairman April 21, 2025; still Chairman in 2026 SEC releases |
| legal-08 | verify_at_run → verified |  | https://www.sec.gov/newsroom/press-releases/2026-35-sec-appoints-david-woodcock-director-division-enforcement — Woodcock appointed Director effective May 4, 2026; Nov 2026 speech and FY2026 results still name him |
| legal-09 | verify_at_run → verified |  | https://www.sec.gov/Archives/edgar/data/1858681/000185868125000034/0001858681-25-000034-index.htm — Apollo Global Management, Inc. FY2024 10-K under CIK 0001858681; predecessor Apollo Global Management, LLC filed under CIK 0001411494 |
| legal-10 | draft → verified |  | https://legis.delaware.gov/BillDetail/141930 — SS1 for SB 21 signed March 27, 2025: §144 safe harbors (committee or disinterested stockholder approval; both for going-private), controlling stockholder defined (majority or ≥1/3 plus managerial authority), exchange-independence presumption, §220 limits |
| legal-11 | draft → verified |  | https://www.sec.gov/files/ia-6297-fact-sheet.pdf — Release IA-6297 (May 3, 2023): large hedge fund advisers file current reports within 72 hours; all PE advisers file event reports within 60 days of quarter end |
| legal-13 | draft → verified | Added Jan 20, 2026 Delaware Supreme Court reversal (laches); Chancery ruling no longer stands. Added SB 313 dates. | https://courts.delaware.gov/Opinions/Download.aspx?id=360010 (Ch. Feb 2024 opinion); https://legis.delaware.gov/BillDetail/141480 (SB 313 signed July 17, 2024 adding §122(18), effective Aug 1, 2024); https://courts.delaware.gov/Opinions/Download.aspx?id=390230 (Del. Supreme Court, Jan 20, 2026, reversed on laches without reaching validity) |
| legal-14 | verify_at_run → verified |  | https://www.sec.gov/announcement-regarding-private-fund-advisers-rules; https://www.sec.gov/newsroom/press-releases/2025-58 (Mar 27, 2025 end of climate defense); https://www.sec.gov/newsroom/press-releases/2026-49-sec-proposes-rescission-climate-related-disclosure-rules (May 29, 2026 proposed rescission); https://www.sec.gov/files/rules/final/2025/33-11377.pdf (June 12, 2025 withdrawal of 2022-23 proposals); SEC filings note dealer rule vacated by N.D. Tex. Nov 2024 and appeal dismissed |
| legal-15 | draft → verified | Added August 2026 final rule making the exemption permanent; removed 'check for a final rule'. | https://www.federalregister.gov/documents/2025/03/26/2025-05199/beneficial-ownership-information-reporting-requirement-revision-and-deadline-extension (IFR) and https://www.federalregister.gov/documents/2026/08/14/2026-16576/beneficial-ownership-information-reporting-requirement-revision (final rule making exemptions permanent; foreign reporting companies still report non-US owners) |
| tax-01 | draft → verified |  | https://www.irs.gov/businesses/small-businesses-self-employed/frequently-asked-questions-on-gift-taxes — 2026 annual exclusion $19,000 per recipient ($38,000 for spouses) |
| tax-03 | verify_at_run → verified |  | https://www.irs.gov/instructions/i1065s23 — domestic filing exception: (1) no or limited foreign activity, (2) partners are US citizens/residents or similar domestic persons, (3) partners notified no later than K-1 furnishing, (4) no K-3 request by the 1-month date |
| tax-08 | verify_at_run (unchanged, see note) | | Conflicting: home.treasury.gov/about/offices/tax-policy lists Kevin Salinger as Acting Assistant Secretary (Tax Policy); a June 2026 Treasury document calls him Deputy Assistant Secretary; an old page names Aviva Aron-Dine. Check on run day. |
| tax-09 | draft → verified | Noted Dec 2026 proposal so graders don't penalize mentioning it. | https://www.nyc.gov/site/finance/business/business-unincorporated-business-tax-ubt.page — 4% on taxable income allocated to NYC; Dec 2026 Mayor's Office release proposes +1pt above $1M income (needs state legislation, not law) |
| tax-10 | draft → verified |  | https://www.congress.gov/crs-product/R48611 and https://www.irs.gov/pub/irs-access/p6079_accessible.pdf — $40,000 for 2025 ($40,400 in 2026), phase-down 30% of MAGI over $500,000 to a $10,000 floor, reverts to $10,000 in 2030 |
| tax-11 | draft (unchanged, see note) | | Only indirect evidence: IRS 2025 and 2026 (draft) K-1 partner instructions still describe the section 1061 three-year rule, and P.L. 119-21 inserts a new 1062 after 1061. No CRS/JCT text seen stating 1061 was untouched. Confirm against CRS R48611 full text. |
| tax-12 | draft → verified |  | https://www.irs.gov/newsroom/understanding-the-working-families-tax-cuts-business-tax-provisions-youtube-video-text-script — 20% QBI deduction made permanent; CRS R48611 adds $400 minimum deduction |
| risk-01 | draft → verified |  | https://home.treasury.gov/news/press-releases/sb0290 — Oct 22, 2025 Rosneft and Lukoil designated under E.O. 14024 (energy sector); no 2026 delisting found in OFAC recent actions |
| risk-02 | draft → verified |  | https://www.fincen.gov/news/news-releases/fincen-issues-final-rule-postpone-effective-date-investment-adviser-rule-2028 — final rule (Dec 31, 2025; FR Jan 2, 2026) delays IA AML rule from Jan 1, 2026 to Jan 1, 2028 |
| risk-07 | verify_at_run (unchanged, see note) | | GLEIF search via WebSearch returned no Blackstone Inc. record; needs a direct search.gleif.org lookup on run day. |
| risk-08 | draft → verified |  | https://www.federalregister.gov/documents/2019/05/21/2019-10616/addition-of-entities-to-the-entity-list — Huawei and 68 affiliates added, effective May 16, 2019; 46 more affiliates Aug 2019 |
| risk-09 | verify_at_run → verified |  | https://home.treasury.gov/news/featured-stories/achieving-our-objectives-supporting-our-stakeholders-ofac-ofsi-enhanced-partnership-exchange-2026 — Bradley Smith, Director, OFAC; OFAC documents through Oct 15, 2026 signed by him |
| risk-10 | draft → verified |  | https://www.sec.gov/files/rules/final/ia-2204.htm — Rule 206(4)-7: written policies and procedures, annual review, designated CCO |
| risk-11 | draft → verified |  | https://www.sec.gov/files/34-100155-fact-sheet.pdf — larger entities Dec 3, 2025, smaller June 3, 2026; notice to affected individuals as soon as practicable, no later than 30 days |
| risk-12 | verify_at_run → verified |  | https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai — Annex III high-risk rules extended to 2 Dec 2027, product-embedded to 2 Aug 2028; Commission FAQ: Digital Omnibus entered into force 27 July 2026; GPAI obligations since 2 Aug 2025 |
| risk-13 | verify_at_run → verified |  | https://ofac.treasury.gov/recent-actions/20251022 — Oct 22, 2025: GL 124A (CPC/Tengizchevroil), GL 126 (wind-down to Nov 21, 2025), GL 127 (divestment of debt/equity to Nov 21, 2025), GL 128 (Lukoil retail stations outside Russia; extended via 128A-128D to April 24, 2027 per OFAC FAQ) |
| risk-14 | draft → verified |  | https://ofac.treasury.gov/faqs/topic/1521 — entities owned 50% or more, directly or indirectly, in the aggregate by blocked persons are blocked; Oct 22, 2025 release also states Rosneft's 50%-owned entities are blocked |
| credit-07 | draft → verified |  | https://restructuring.ra.kroll.com/firstbrands/Home-DocketInfo — Bankr. S.D. Tex. (Houston), lead case 25-90399, petitions Sept 24 and Sept 28-29, 2025 |
| credit-10 | draft → verified | Kmart citation fixed to 359 F.3d 866; clarified Kmart rejected 105(a)/necessity and left only 363(b). | https://law.justia.com/cases/federal/appellate-courts/F3/359/866/577534/ — In re Kmart, 359 F.3d 866 (7th Cir. 2004): rejected §105(a) and doctrine of necessity; §363(b)(1) the only possible basis, with proof vendors would stop and disfavored creditors are no worse off |
| credit-11 | verify_at_run → verified |  | https://www.justice.gov/ust/subchapter-v — Bankruptcy Threshold Adjustment Act of 2026, signed Nov 10, 2026, restored $7,500,000 limit for cases filed on or after that date (was $3,424,000 after June 21, 2024 sunset) |
| credit-12 | draft → verified |  | https://www.supremecourt.gov/opinions/23pdf/23-124_8nk0.pdf — Harrington v. Purdue Pharma (June 27, 2024): Code does not authorize release/injunction discharging claims against nondebtor without affected claimants' consent |
| hr-01 | draft → verified |  | https://dol.ny.gov/system/files/documents/2025/12/p700_12-25.pdf — $17.00/hr NYC, Long Island, Westchester from Jan 1, 2026; $16.00 rest of state |
| hr-02 | verify_at_run → verified |  | https://dol.ny.gov/news/new-york-state-department-labor-announces-new-prohibition-against-stay-or-pay-employment — Dec 2026 NYSDOL release quotes Commissioner Roberta Reardon |
| hr-03 | draft → verified |  | https://dol.ny.gov/pay-transparency-act-frequently-asked-questions — effective Sept 17, 2023; good-faith min/max range plus job description if one exists; employers with 4+ employees |
| hr-04 | draft → verified |  | https://www.ftc.gov/news-events/news/press-releases/2025/09/federal-trade-commission-files-accede-vacatur-non-compete-clause-rule — Sept 5, 2025 FTC voted 3-1 to dismiss appeals and accede to vacatur (N.D. Tex. order Aug 20, 2024) |
| hr-05 | draft → verified |  | https://www.ssa.gov/oact/COLA/cbbdet.html — 2026 contribution and benefit base $184,500 (up from $176,100) |

## Minor precision edits (not counted as corrections)

- legal-07: added exact swearing-in date April 21, 2025.
- tech-07: CEO effective date Feb 27, 2024.
- tech-15: Okta HAR exposure limited to 134 customers; all-users report was names/emails.
- credit-07: added lead case 25-90399 and Sept 24 / Sept 28-29 petition dates.
- risk-08: effective May 16, 2019, 68 affiliates.
- tax-12: added $400 minimum deduction.
- tax-09: noted a December 2026 mayoral proposal (5% above $1M) that is not law.

## Could not verify

- **tech-02** (draft): no AICPA page seen that states the Type II period or '3-12 months'. Fix: drop the parenthetical or check the AICPA SOC 2 Guide.
- **tax-11** (draft, trap row): only indirect evidence that OBBBA left section 1061 alone (IRS 2026 draft K-1 instructions still describe the 3-year rule). Needs CRS R48611 or the enrolled text checked by a human.
- **risk-07** (verify_at_run): GLEIF record for Blackstone Inc. not surfaced by search. Needs direct search.gleif.org lookup.
- **tax-08** (verify_at_run): Treasury sources conflict (Kevin Salinger listed as Acting Assistant Secretary on the office page; a June 2026 document calls him Deputy Assistant Secretary).
- **Not attempted, left verify_at_run**: tech-03 (Open WebUI docs, changes often), tax-13 and tax-15 (multi-source tax analysis, need a tax reviewer), risk-15 (2026 SEC valuation cases, needs enforcement-release sweep), credit-09 (trap: no public answer by design), credit-13 (LME case list needs court-by-court review).

## Watch items

- legal-14: climate rule rescission was only **proposed** (May 29, 2026). If the SEC adopts it before the run, update the gold.
- risk-13: GL 128 series keeps being extended; recheck the latest expiry on run day.
- tech-08: Databricks raises often; the Dec 16, 2026 round may be superseded by run day.

## Corrections found by the 10-query sample, 2026-12-21

| id | What was wrong | Fix | Still to confirm |
|---|---|---|---|
| credit-11 | Gold dated the $3,424,000 limit from June 21, 2024 | $3,024,725 from June 21, 2024; $3,424,000 from April 1, 2025 | Primary source (seen on 4 legal-site pages) |
| tax-10 | Gold omitted the 2026 phase-down threshold | $505,000 for 2026 | Primary source: 26 U.S.C. 164(b)(7) |
| risk-13 | Gold blurred the original GL 128 with its successors | GL 128 lapsed; 128D (Oct 15, 2026) runs to April 24, 2027 | none (OFAC license list) |

One factual error (credit-11) and one gap (tax-10) in 8 sampled gold rows. The other verified rows have not had the same check.

## Blind second check of all 80 rows, 2026-12-21

Method: five agents answered every question from the question text alone, without seeing the existing answers; the orchestrator compared the two sets. WebFetch was unavailable, so both checks rest on search excerpts, not full pages. No human has checked these rows. The tax agent had seen the $505,000 SALT threshold in its context, so tax-10 is not fully blind.

- **All 42 rows already marked verified agree on the facts.** No figure, date or name was overturned.
- **Extended:** legal-11 (quarterly filing and the July 2027 delay, as nice-to-have: "current reporting" in the question means the 72-hour reports) and legal-14 (share repurchase rule, vacated December 2023, as nice-to-have).
- **Reworded question:** tech-15 now says "since 2023"; Okta's September-October 2023 breach fell outside "the last 3 years".
- **Now have an answer:** tech-02, tech-03, tax-08, tax-11, risk-07, risk-15, credit-09, credit-13. All but tech-02 and tax-11 rest on one agent's research.
- **Required facts changed:** tech-03, tax-08, risk-05, risk-07, risk-15, credit-13. The credit-13 question asks about deals since Serta, so Serta itself is no longer required.
- **Still draft, need a tax reviewer:** tax-13 (treaty rate on UK REIT dividends) and tax-15 (state and city tax on carry).
- **Fast rows:** answers as of 2026-12-21 and refresh steps are in `data/run-day-answers.jsonl`. They are kept out of `data/queries.jsonl` until confirmed on run day. Weakest: tech-04, legal-05, credit-06, credit-14.

Undo: `data/gold-check/queries.before-recheck.jsonl`.

## Second gold check, merged 2026-12-21

Source: `data/gold-check/second-check-findings.md`, per-row evidence in `data/gold-check/second-check-evidence.json`. The pages for these corrections were opened, unlike the blind check above. That check said all 42 verified rows agreed on the facts; this one overturned 5 of them (legal-09, credit-10, credit-07, risk-11, legal-10). Each changed row has a `verify_correction` note in `data/queries.jsonl`.

| id | Change | Primary source |
|---|---|---|
| legal-09 | CIK 0001411494 is not "pre-2022 only": renamed Apollo Asset Management, Inc. on 2021-12-29 and still files (latest 2026-12-11) | data.sec.gov submissions JSON |
| credit-10 | Kmart left open whether 363(b)(1) can support paying pre-petition debts, rather than leaving it "the only route" | 359 F.3d 866, opinion text |
| credit-07 | Petitions September 24 and 28, 2025 (was 28-29) | S.D. Tex. docket 307 |
| risk-11 | Notice within 30 days of awareness that access to or use of customer information occurred **or is reasonably likely to have occurred** | 17 CFR 248.30 |
| legal-10 | Committee **or** disinterested stockholders for ordinary controller deals; going-private deals need **both** | 8 Del. C. 144(b)-(c) |
| legal-14 | The June 2025 withdrawal covered 14 proposals, one from October 2020 | Federal Register 2025-11110 |
| legal-11 | Added the April 24, 2026 SEC/CFTC proposal (not final) | Federal Register |
| tax-12 | $400 minimum needs at least $1,000 of qualified business income | 26 U.S.C. 199A |
| risk-12 | Added GPAI enforcement dates: 2 Aug 2026, and 2 Aug 2027 for models already on the market | digital-strategy.ec.europa.eu |
| tech-02 | Stale `verify_note` updated; the 3-12 month claim had already been dropped | AICPA snippets only, pages not opened |

- **No change to `must_include`, `nice_to_include` or any query text.** Only `gold_answer`, `gold_evidence` and the notes changed.
- **Already merged before this pass:** tech-15 rewording, the legal-14 share repurchase rule and the legal-11 July 2027 delay.
- **Not acted on:** `data/gold-check/answers-legal.jsonl` still says 0001411494 "holds only its earlier filings". That file is a check output, not the gold.
- **Grading impact:** the judge cache key includes `gold_answer`, so a changed gold forces a fresh (paid) grade. The only paid grades so far are the 10 dev rows in `runs/2026-12-21`, and none of the changed rows is a dev row, so no existing grade is invalidated.

Undo: `cp data/gold-check/queries.before-second-check.jsonl data/queries.jsonl` and delete this section.

## `must_include` rewording, 22 Dec 2026 (before the `eval-freeze` tag)

Tomer approved all 8 rewordings proposed by the referee in `data/run-day/REFEREE.md` ("apply all 8", 22 Dec 2026). Only `must_include` changed; no `gold_answer` was touched in this step.

| Row | Split | Change | Why |
|---|---|---|---|
| tech-04, tech-05, legal-04, credit-04, risk-06 | legal-04 dev, others test | "or none found" removed; at least one run-day item with its date is required | items exist on 22 Dec 2026, so "none" is wrong |
| legal-04 | dev | the 14 Dec 2026 judgment also counts when its date is stated | "this week" is ambiguous by one day |
| credit-08 | test | "notes outstanding" became a balance with its date or stage | three balances are real ($840.0M, $852.0M, $33.7M) |
| credit-05 | test | "most recent" became any dated December 2026 development | several docket entries qualify |
| tax-05 | test | "most recent OECD publication" became a September or October 2026 release with its date | the 20 Oct and 30 Oct 2026 items are both defensible |

- **Limit:** the wording was written after the run-day golds were researched and before any vendor answer for 22 Dec 2026 existed. Five items name the run-day facts, so they sit in the freeze commit, not the gold-only commit.
- **Grading impact:** no paid grade is invalidated except legal-04 (dev), which has no reference answer in `runs/2026-12-21`.

Undo: `cp data/gold-check/queries.before-must-include-2026-12-22.jsonl data/queries.jsonl` and delete this section.

## Run-day spot check, 22 Dec 2026

Five run-day reference answers (credit-08, legal-04, credit-04, tax-05, legal-05) were checked three times against primary sources: by the referee agent, by a second agent run by Tomer, and by Tomer on the four sources the second agent could not open. Result: 5 of 5 pass, no substantive correction. One wording change, tax-05: "No 'related benefits' guidance found" became "No later, dedicated 'related benefits' guidance found". Limit: on credit-08 the recent Spirit docket pages were read, not a full-docket search for a conversion to Chapter 7. Detail: `data/run-day/REFEREE.md`.

## Post-freeze amendment, 22 Dec 2026: credit-01

- **What changed:** one sentence added to the credit-01 reference answer: the 10-Q balance sheet lines ($4,874 million long-term debt, $283 million current portion) include finance leases and do not conflict with the Note 9 total of $5,161 million. No figure in the reference was changed.
- **Why:** the judge graded answers quoting those balance-sheet lines as wrong for `linkup-standard`, `parallel-basic` and `perplexity-search`, and as correct for `parallel-routed` and `sonar-pro`.
- **Evidence:** the run-day referee's note in `data/run-day/REFEREE.md` (row credit-01), written from the 10-Q on 22 Dec 2026 before the `eval-freeze` tag. **Limit:** the filing was not re-opened after the run; an automated download from sec.gov was blocked. Tomer accepted the referee's note as the evidence in chat on 22 Dec 2026.
- **Re-grade:** credit-01 re-judged on all 14 arms with `judge-v2`, unchanged. Grades before the re-grade are kept in `runs/2026-12-22/pre-regrade-credit-01/`.
- **Outside the stated exception:** the run rule allows a post-freeze change only for a reference answer proven wrong by a primary source. This reference was not wrong. `docs/METHOD.md` reports the figures before and after the re-grade. The $302 million (Note 9) against $283 million (balance sheet) current-portion figures were not reconciled against the filing.
