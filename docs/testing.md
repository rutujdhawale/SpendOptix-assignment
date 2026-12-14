# Testing

## How to run

```bash
python -m unittest discover -s tests -v
```

The suite runs the real pipeline once against `data/raw` before any assertion. There are no fixtures and no mocked modules. If a raw value or a cleaning rule changes, the tests either fail or the expected numbers are recomputed from the same source the console uses.

Latest run: 22 tests, all passing, on Python 3.11.5, Windows, 13 December 2026.

## What is covered

### Raw preservation

- The raw export still has 16 rows, row ids 1 to 16, and a reach sum of 1,059.8M.
- The audience file still sums to 100 for gender, 100 for age and 101 for income. The 101 is asserted as the known bad state, so a future fix would fail this test on purpose and force the docs to change with it.

### Parsing

- `Telugu, Tamil, + Hindi` returns three canonical languages and a `stray_plus` flag.
- `Multilingual` returns no language and a `multilingual` flag, because it is not a targetable value.
- Repeated languages collapse case insensitively, so `Hindi, hindi, English` becomes `Hindi, English`.
- Entity aliases resolve as intended, covering `ndtv.in`, `NDTV`, `ndtv.com`, `Dainik Bhaskar`, `bhaskar.com`, `Way2News - Short News App`, `JioHotstar` and `dailyhunt.in`.
- Taxonomy splitting maps `Mobile OTT` plus `App, OTT` to App and Mobile with a mixed flag, `CTV` to Connected TV, and `Web/mWeb` to Web with a blended device.

### Cleaned data

- The cleaned CSV keeps all 16 rows in the original order.
- Entity count is 11 and duplicate rows are 5, so no alias silently disappears.
- Every trust score is between 0 and 100, issue codes are unique per row, and the lowest score is on row 13.
- Every issue has a valid severity, a fix and a planner impact, and every id matches `I-NNN`.
- The three walled garden rows are exactly 3, 4 and 5, and every `WALLED-GARDEN` issue is critical.
- Language flags land on the right rows: conflict on 6, unverified on 8, format on 13, non actionable on 14.
- The income sum is reported as 101, the audience is not in inventory, and at least one note says 101.
- The mechanical women 25-34 estimate equals `18 x 0.38 x 0.26`, so the arithmetic cannot drift from the raw file.

### Planner

- Every result has a floor below INR 100 and either Hindi in its languages or a `Multilingual` raw label.
- No result scores above 90.
- The sort key is reproduced independently and matches the output, and the top row is 7.
- Rows 6 and 8 are named as hidden by a bad label.
- Every exclusion has a reason, and both reason types (no Hindi, floor at or above INR 100) appear.
- Coverage admits that geography and the gender-age cell are missing and that language data exists.

### Verification

- At least three rows are positively verified; among the six checked rows, exactly 1, 6 and 9 are verified and exactly 3, 4 and 5 are contradicted.
- Every checked row points to an evidence file that exists on disk.
- Every checked row has at least one `row_errors` entry.
- All four console payload files exist after the pipeline runs.

## Invariants the suite protects

1. Raw files are never edited. Tests read them directly and compare to cleaned output.
2. Every number in the console comes from the pipeline. The HTML has no typed figures.
3. A trust score is always explained by at least one issue or is 100.
4. A row that cannot be bought in DV360 is never in the planner result set.
5. The brief's hard constraints are enforced before ranking, not after.
6. Missing data is represented as missing, never as a zero score that looks like a measured zero.

## Manual checks done

- Opened `web/index.html` directly from the file system with no server and no network.
- Confirmed all six tabs render and switch without console errors.
- Searched `bhaskar` in Inventory: two rows, and the corrected cell shows Marathi struck through with Hindi beside it.
- Opened row 13 in the drawer: five issues with severity badges and fixes, verification badge present.
- Checked the Issues tab shows 47 rows and filters by severity and scope.
- Checked the Planner tab shows seven candidates, two flagged rows, the two unknown constraints, and the hidden by bad label callout.
- Checked Verification shows six cards, including the verbatim Facebook quote.
- Checked Audience shows gender 100, age 100, income 101 with the failure styled and the 1.78M estimate labelled as an illustration.
- Resized the viewport to a mobile width to confirm the layout collapses to one column.

## What is not tested

- Visual regression and pixel layout. There is no screenshot baseline in the repo.
- Cross browser behaviour beyond Chromium based browsers.
- Live seller files. Verification reflects the captures on disk, not a fresh fetch.
- The truth of seller claims beyond the programmatic question. Reach and floor are not validated.
- Accessibility audit beyond semantic HTML and keyboard reachable buttons.
- The office network or a real DV360 activation, which cannot be tested from a take-home.

## If I had more time

- Add a golden file test that diffs the entire `dataset.json` against a checked in copy, so any unintended change is obvious in review.
- Add a live verification script that re fetches the six seller files and reports drift, run weekly rather than on every test.
- Add a property test that every row label resolves to exactly one entity and that no alias is a substring of another alias in a conflicting rule.
- Add a small browser test with Playwright for the three highest value interactions: filter, drawer, tab switch.
