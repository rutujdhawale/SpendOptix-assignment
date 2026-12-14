# Architecture

## Shape

The submission is a small data product with four layers:

```
data/raw  ->  scripts/clean_data.py  ->  data/cleaned  ->  web/ (static console)
                        |
                        +-> web/data/dataset.js, verification.js
                        +-> tests/test_cleaning.py (runs the same pipeline)
```

There is no server, database or build step. The pipeline is the single source of truth, and the console is a read only view of its output. That is deliberate for a 16 row dataset: a backend would hide the logic and add a failure mode without improving the answer.

## Pipeline

`scripts/clean_data.py` is about 1,000 lines of Python standard library. It runs in well under a second.

1. Read `inventory_raw.csv`, `audience_tv9hindi_raw.csv` and `verification.json`.
2. Cast reach and floor to numbers, keep text fields untouched.
3. Resolve each `site_or_app` to an entity with ordered alias rules.
4. Parse the language string into canonical values plus flags. Apply authored corrections for rows 6 and 8 into a separate effective field.
5. Split platform and environment into channel and device, with taxonomy flags.
6. Build row issues from the computed facts and the authored language checks, then add dataset issues.
7. Assign issue ids, deduplicate codes per row, and compute trust as 100 minus the severity weights.
8. Rank rows for the planner brief under hard filters (Hindi, floor under INR 100) and soft scoring (news, mobile, language evidence, floor).
9. Emit CSV, JSON and JS payloads.

The pipeline is deterministic. Given the same raw files it produces byte identical output, apart from the fixed `as_of` date, which is a constant in the script.

## Entity resolution

Rules are an ordered list of `(entity_id, aliases, canonical_name, vertical, verification, note)`. The label is lowercased, stripped to alphanumerics, and the first rule whose alias is a substring wins. Examples:

- `ndtv.in`, `NDTV`, `ndtv.com` all resolve to `ndtv`.
- `Dainik Bhaskar` and `bhaskar.com` resolve to `dainik-bhaskar`.
- `Way2News - Short News App` resolves to `way2news`.

This is intentionally conservative. A missed alias splits a publisher into two entities, which is visible as an unexpected row count. A false positive would merge two publishers, which is worse, so aliases are narrow. Rows that match no rule get a slug and the issue register would show them as unverified with a generic note.

The entity map is exported to `data/cleaned/entity_map.csv` with row list, max reach and sum reach, so the 193.1M overstatement can be audited without reading code.

## Issue model

Every issue has a scope (`row` or `dataset`), an optional row number and entity, a code, a severity, a title, a detail, a planner impact, a fix, and optional evidence. Codes are stable strings a team can filter on:

- Reach: `REACH-DOUBLE-COUNT`, `REACH-SHARED-ACROSS-ROWS`, `REACH-DEFINITION`
- Buyability: `WALLED-GARDEN`
- Language: `LANG-CONFLICT`, `LANG-UNVERIFIED`, `LANG-FORMAT`, `LANG-NONACTIONABLE`
- Taxonomy: `TAXONOMY-MIXED`, `TAXONOMY-SPLIT`, `DEVICE-BLENDED`, `MEDIA-INCONSISTENT`
- Price: `FLOOR-UNIT`, `FLOOR-FLAT`, `FLOOR-PLACEHOLDER`
- Audience: `AUDIENCE-ORPHAN`, `AUDIENCE-INCOME-SUM`, `AUDIENCE-NO-GEO`, `AUDIENCE-NO-JOINT`, `AUDIENCE-NO-SOURCE`
- Provenance: `PROVENANCE`

Severity weights are critical 30, high 20, medium 10, low 5. Trust is `max(0, 100 - sum(weights for that row))`. Dataset issues do not reduce any row score because they are not the row's fault; they appear in the register and in the KPI panel. The score is a filter aid, not a measurement, and the docs say so.

## Planner contract

The brief is encoded once in the payload:

```json
{
  "language": "Hindi",
  "vertical": "news",
  "device": "Mobile",
  "geo": "Uttar Pradesh",
  "gender": "Female",
  "age": "25-34",
  "floor_max": 100
}
```

Hard filters, applied before scoring:

- The row must be Hindi, either as an effective language or through the corrected label.
- The floor must be below INR 100.

Soft score out of 90:

| Component | Max | Rule |
|---|---|---|
| Language evidence | 30 | Hindi only 30, Hindi among several 22, corrected 30, multilingual 10, none 0 |
| News vertical | 25 | News 25, aggregator 18, other 0 |
| Mobile delivery | 20 | App 20, Web 12, other 0 |
| Floor under INR 100 | 15 | Below 100 15, otherwise 0 |
| UP and women 25-34 evidence | 10 | 0 for every row, because no row has it |

Ranking key: flagged first (trust below 50 or contradicted), then score desc, trust desc, reach desc, row asc. Flagged rows are shown in a separate section so a high score cannot hide a low trust row. The five coverage flags (`language`, `mobile`, `news`, `floor`, `geo`, `gender_age`) are emitted so the UI can show which parts of the brief the data can answer.

Why floor is both a filter and a scored component: as a filter it answers the brief; as a component it documents the CPM fit in the explanation. Every surviving row earns the 15, so it does not distort the ordering, and the test suite asserts the filter holds.

## Outputs

| File | Purpose |
|---|---|
| `data/cleaned/inventory_clean.csv` | The cleaned file for the submission. All 16 rows, derived fields, trust, verification, fix notes. |
| `data/cleaned/issues.csv` | Full issue register, one row per issue, 47 rows. |
| `data/cleaned/entity_map.csv` | Publisher rollup with max and sum reach, used to prove double counting. |
| `data/cleaned/audience_clean.csv` | Audience long file with group sums and a pass or fail flag. |
| `data/cleaned/verification.json` | Authored verification record, copied for download. |
| `web/data/dataset.json` | Complete console payload. |
| `web/data/dataset.js` | Same payload as `window.SPENDOPTIX_DATA`. |
| `web/data/verification.json` / `.js` | Verification for the console, JSON and JS. |

The JS mirrors exist because the console is opened from `file://` during a walkthrough, and browsers block `fetch()` of local JSON. A double click works. The JSON files are still the canonical machine readable output for anyone who wants to load them with pandas or jq.

## Console

Three files, no framework, no CDN:

- `index.html`: semantic shell, six tabs, filters, tables, drawer, footer.
- `styles.css`: a light interface with grouped badges and progress bars. Trust and severity have their own colour ramps.
- `app.js`: renders from `window.SPENDOPTIX_DATA` and `window.SPENDOPTIX_VERIFICATION`, handles tabs, filters, sorting and the row drawer.

Design choices:

- The Overview leads with the overstatement and the seller evidence, because those are the two numbers that change a decision.
- The Inventory is a table rather than cards because planners compare rows and 16 fits on one screen.
- Row detail is a drawer, so the plan stays visible while the issue list is open.
- The Planner brief shows score components and gaps as text. A single rank would hide the unknown constraints, which are the most important finding.
- Verification cards show the quote and the source file, so a reviewer can check the claim without leaving the page.
- The Audience tab shows the 101% failure in red and explains why the women 25-34 cell is an illustration.

The console has no external requests. It works on a plane, in a locked down review environment, and from a PDF attachment folder.

## Tests

`tests/test_cleaning.py` imports the pipeline as a module, runs `main()` once, and asserts on the payload and files. It covers raw preservation, parsing edge cases, entity aliases, taxonomy, trust bounds, walled garden flags, language flags, audience sums, the mechanical estimate, planner constraints and order, hidden rows, verification files and payload existence. See `docs/testing.md`.

## Extension points

- A new publisher is one row in the raw CSV plus, if the name is ambiguous, one alias rule.
- A new issue is a check in the row loop or the dataset list, plus a code and a test.
- A new verification is an entry in `data/raw/verification.json` and a saved file under `evidence/`.
- A real backend would replace the JS mirrors with an API and keep the same payload contract. The tests would run against the API response shape.
