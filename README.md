# SpendOptix planner trust console

A take-home submission for the SpendOptix Junior Product Manager role. The brief asked for data trust work on a 16-row inventory export: rank the top data issues, verify rows against public sources, answer one media plan question, and optionally build a dedupe or crawler script.

This repo answers all four with a reproducible pipeline, a static console that opens without a server, tests, and documentation.

## Results at a glance

| Metric | Value |
|---|---|
| Rows exported | 16 |
| Distinct publishers after entity resolution | 11 |
| Reach if rows are summed | 1,059.8M |
| Reach with one surface per publisher | 866.7M (193.1M overstated) |
| Issues found | 47 (4 critical, 20 high, 14 medium, 9 low) |
| Rows verified programmatic | 5 (3 checked directly, 2 inherit a publisher seller file) |
| Rows contradicted by public sources | 3 |
| Average trust score | 68.4 of 100 |
| Rows under INR 100 floor | 12 (9 sit at exactly INR 60) |

Top planner matches for "Hindi news, mobile, Uttar Pradesh, women 25-34, floor under INR 100": Dainik Bhaskar app (row 7, score 90, trust 75), Zee News app (row 8, 90, 75), NDTV app (row 11, 82, 80), sarkariresult.com (row 16, 57, 85), Dailyhunt (row 14, 55, 75). UP and women 25-34 are marked missing, not guessed.

## Dashboard Preview

### Executive Overview
![Executive Overview](assets/screenshots/overview.png)

### Inventory Explorer & Slide-over Defect Inspector
![Inventory Explorer](assets/screenshots/inventory.png)

### Planner Brief Simulation
![Planner Brief Simulation](assets/screenshots/planner-brief.png)

### Public Source Verification
![Public Source Verification](assets/screenshots/verification.png)

## Run it

```bash
python scripts/clean_data.py
python -m unittest discover -s tests -v
```

Then open `web/index.html` by double clicking it. The console reads `web/data/dataset.js` and `web/data/verification.js`, so it works from `file://` with no server and no network.

Python 3.9 or newer, standard library only. Node is not required.

## What is in the repo

```
data/raw/            the 16 rows exactly as exported, plus the tv9hindi split and verification notes
data/cleaned/        generated inventory, issues, entity map, audience and verification
scripts/clean_data.py  the whole pipeline, stdlib only
tests/               22 unit tests over raw data, parsing, cleaning, planner and verification
web/                 static console (index.html, styles.css, app.js, data/)
evidence/            verbatim ads.txt and app-ads.txt captures cited in verification
docs/                problem understanding, analysis, strategy, architecture, testing, decisions, walkthrough, Q&A
SUBMISSION.md        the two page answer document
```

## The cleaned file

`data/cleaned/inventory_clean.csv` keeps all 16 raw rows and adds:

- `entity_id` and `canonical_name`, so duplicate publishers can be linked.
- `channel` and `device`, split out of the two mixed taxonomy columns.
- `languages`, `effective_languages`, `language_raw` and `language_corrected`, so a correction never hides the original value.
- `issue_codes`, `issue_count` and `trust_score`, so a planner can filter on defensibility.
- `verification` and `fix_notes`, so every row says what is known and what to do next.

The full register, including the 11 dataset level issues, is `data/cleaned/issues.csv`. Entity deduplication is `data/cleaned/entity_map.csv`. The audience check is `data/cleaned/audience_clean.csv`.

## Assumptions

- Floor is a gross INR CPM, because the column is named `floor_cpm_inr`.
- Reach means people, not households.
- Rows 6 and 8 are corrected to Hindi on the strength of the publisher's own brand and site. The exported label stays in `language_raw` and every derived value is flagged.
- Entity linking is name based. Merging is safe; a missed alias would split a publisher, never join two.
- Verification reflects files read on 13 December 2026.

## Tests

`python -m unittest discover -s tests -v` runs 22 tests. They cover the raw row count and reach sum, language parsing edge cases, entity aliases, taxonomy splitting, trust score bounds, walled garden flags, language flags, the 101% income sum, the mechanical women 25-34 arithmetic, planner hard constraints and ordering, hidden rows, verification files, and console payloads. The suite runs the real pipeline against `data/raw`, so a change in the data or the rules breaks the tests.

## Demo sequence

1. `python scripts/clean_data.py`, then read the printed row, reach, issue and trust totals.
2. Open `web/index.html`. Overview shows the KPIs and the five ranked findings.
3. Inventory: search `bhaskar`, show the corrected Marathi to Hindi cell, open row 13 to see five issues and the fix for each.
4. Issues: filter to critical and read the four critical entries.
5. Planner brief: show the two unknown constraints, the ranked cards with score bars and gaps, and the "hidden by bad labels" callout.
6. Verification: open the facebook card and read the quote from its own seller file.
7. Audience: show the income sum at 101% and the explanation of why women 25-34 in UP cannot be measured.
8. Close on `SUBMISSION.md` and the four questions to the seller.
