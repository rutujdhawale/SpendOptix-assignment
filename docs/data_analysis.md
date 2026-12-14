# Data analysis

## Method

The pipeline in `scripts/clean_data.py` reads the three raw files, resolves each row to a publisher entity, parses language and taxonomy, attaches issues with a severity, scores the row for trust, ranks the row against the planner brief, and writes the cleaned files and the console payload. Every figure in this document is printed by that script or written by it into `data/cleaned/` and `web/data/`. Nothing is typed in by hand.

Raw inputs:

- `data/raw/inventory_raw.csv`: the 16 rows from the brief, byte faithful to the PDF, including the odd strings `App, OTT`, `Telugu, Tamil, + Hindi` and `Multilingual`.
- `data/raw/audience_tv9hindi_raw.csv`: the tv9hindi.com split, long format, one row per bucket.
- `data/raw/verification.json`: the authored verification write ups, with the source, HTTP status, seller list and verdict for each checked row.

The pipeline never edits the raw files. Corrections live in separate derived columns, and the original label stays visible next to the corrected one.

## Dataset shape

| Metric | Value |
|---|---|
| Rows | 16 |
| Distinct publishers | 11 |
| Rows that repeat a publisher | 5 |
| Reach, sum of rows | 1,059.8M |
| Reach, largest surface per publisher | 866.7M |
| Overstatement from double counting | 193.1M |
| Rows with floor under INR 100 | 12 |
| Rows with floor exactly INR 60 | 9 |
| Issues | 47 (4 critical, 20 high, 14 medium, 9 low) |
| Average trust score | 68.4 of 100 |

Publisher entities and their rows:

| Entity | Rows | Max reach | Sum reach |
|---|---|---|---|
| JioHotstar | 1, 2 | 330.0 | 460.4 |
| facebook.com | 3 | 315.0 | 315.0 |
| whatsapp.com | 4 | 45.0 | 45.0 |
| Netflix | 5 | 30.0 | 30.0 |
| Dainik Bhaskar | 6, 7 | 31.5 | 54.0 |
| Zee News | 8 | 9.0 | 9.0 |
| NDTV | 9, 10, 11 | 45.0 | 75.2 |
| Way2News | 12, 13 | 13.5 | 23.5 |
| Dailyhunt | 14 | 13.5 | 13.5 |
| Roblox | 15 | 7.2 | 7.2 |
| sarkariresult.com | 16 | 27.0 | 27.0 |

The gap between the two reach columns is the single largest trust problem in the file. Five publishers are double counted, and JioHotstar and NDTV each appear three times in different surface combinations.

## Issue 1: reach is additive across rows of one publisher

The file has no entity id. Rows are written per surface, with the publisher name repeated in free text, sometimes with a small variation: `NDTV`, `ndtv.com`, `ndtv.in`; `Dainik Bhaskar`, `bhaskar.com`; `Way2News`, `Way2News - Short News App`. A planner who filters by name sees several lines and reasonably adds them.

The cost is concrete. JioHotstar mobile (330M) plus JioHotstar CTV (130.4M) reads as 460.4M, almost half a billion people for one streaming service in a country where that is not plausible as unique reach. NDTV web (45M), ndtv.in (18M) and NDTV app (12.2M) read as 75.2M. A shortlist of JioHotstar plus NDTV plus Dainik Bhaskar reads as 589.6M when the largest surfaces only sum to 406.5M, a 183.1M overstatement inside a three publisher shortlist.

Reach also carries no period, geography or uniqueness rule. Integers (`315`, `45`) and one-decimal values (`130.4`, `12.2`) are mixed, which points to several measurement sources merged without normalisation. Nobody can reproduce a number or defend it to a client.

Fix chosen: resolve to entity, keep surface reach as a child, publish the entity maximum, and flag every row that shares an entity.

## Issue 2: walled gardens are presented as open DV360 inventory

The brief says the deals activate in DV360, so the console implies an open or PMP programmatic path. Three rows fail that test on evidence from the publishers themselves:

- facebook.com: the file says inventory can only be purchased from Facebook advertising systems and cannot be purchased programmatically through open exchanges. It lists no sellers or resellers.
- whatsapp.com: no seller file at all, HTTP 404 on a Meta error page. There is also no open web display surface for WhatsApp.
- Netflix: `netflix.com, 1, DIRECT` and nothing else. Netflix authorizes only itself, so its ad tier is not an open exchange line.

All three carry reach numbers and floors that look like ordinary inventory, including 315M at INR 80 for Facebook and 650 CPM for Netflix. A planner can put them in a plan, the client can approve, and the line fails at activation. This is the most expensive class of error because it is discovered last.

Fix chosen: a buying path field, a contradicted verification status, and exclusion from the planner result set.

## Issue 3: language labels contradict the publishers

Language is the first filter a planner touches. Four rows have a problem:

- Row 6, bhaskar.com: labelled Marathi. Dainik Bhaskar is a Hindi daily and bhaskar.com publishes Hindi. Marathi is not its language. A Hindi buy excludes the row; a Marathi buy pays for an audience it cannot use.
- Row 8, Zee News: labelled Punjabi. Zee News is a Hindi news brand. Zee Media does run a Punjabi channel, so the label may belong to a different property merged into this row, but as written it is wrong for the sold app.
- Row 13, Way2News: `Telugu, Tamil, + Hindi`. The stray plus breaks parsing, so a machine filter on language may read the third token as `+ Hindi` or drop it.
- Row 14, Dailyhunt: `Multilingual`. Not a targetable value. Hindi may be available, but the row does not say so.

If the language field is not a controlled list, every downstream join and filter is unreliable. Fix chosen: canonical list, original value kept, correction flagged, and the two corrected rows surfaced as hidden inventory instead of silently dropped.

## Issue 4: platform and environment mix device with channel

Two columns describe one idea each, but the values overlap:

| Platform | Environment | Rows |
|---|---|---|
| Mobile OTT | App, OTT | 1, 13 |
| CTV | CTV | 2, 5 |
| App | App | 7, 8, 11, 12, 15 |
| Web | Web/mWeb | 3, 4, 6, 9, 10, 14, 16 |

`Mobile OTT` mixes device (mobile) with channel (OTT). `App, OTT` mixes channel with distribution model. `Web/mWeb` blends desktop and mobile web, so the mobile share of a "web" row is unknown. A mobile-only brief cannot be filtered without guessing.

Fix chosen: split into channel (App, Web, CTV) and device (Mobile, Desktop, Connected TV, Mixed), keep the raw values for audit, and flag blended rows.

## Issue 5: audience data cannot answer the brief it exists for

The only audience split belongs to tv9hindi.com:

| Group | Values | Sum |
|---|---|---|
| Reach | 18M | n/a |
| Gender | Male 62, Female 38 | 100 |
| Age | 18-24: 18, 25-34: 26, 35-44: 24, 45-54: 14, 55+: 18 | 100 |
| Income | Premium 4, Upper-Middle 12, Middle 27, Lower-Middle 33, Value 25 | 101 |

Four separate problems:

1. tv9hindi.com has no row in the inventory table. The publisher cannot be bought, so its audience cannot be activated.
2. The split is national. There is no state or city cut, so Uttar Pradesh cannot be sized.
3. Gender and age are separate marginals. Women 25-34 can only be produced by multiplication, which assumes independence. The mechanical estimate is 18M x 0.38 x 0.26 = 1.78M, presented as an illustration, not a measurement.
4. Income sums to 101%. At least one bucket is rounded or wrong, and the row is visibly not quality checked.

Fix chosen: join audience to an entity, show coverage as 1 of 11 publishers and 0 of 16 buyable rows, report the 101% as a failure, and show the missing constraints in the planner instead of hiding them.

## Verification

Six rows were checked. Three were chosen for positive verification and three because their claims were cheap to falsify.

Verification is recorded at publisher level. JioHotstar row 2 and NDTV row 10 inherit the seller file read for rows 1 and 9, so five rows carry a verified status even though three were checked directly. This is a statement about who can sell the publisher's inventory, not about that surface's reach or language.

| Row | Publisher | Source | Status | Verdict |
|---|---|---|---|---|
| 9 | NDTV web | ndtv.com/ads.txt | 200, 1,007 lines | Verified programmatic |
| 6 | bhaskar.com | bhaskar.com/ads.txt | 200, 1,089 lines | Verified programmatic, language wrong |
| 1 | JioHotstar app | jiohotstar.com/app-ads.txt | 200, 1,234 lines | Verified programmatic |
| 3 | facebook.com | facebook.com/ads.txt | 200 | Contradicted by its own file |
| 4 | whatsapp.com | whatsapp.com/ads.txt | 404 | No seller file |
| 5 | Netflix | netflix.com/ads.txt | 200 | Self seller only, contradicted |

Seller IDs found for the three verified rows:

- NDTV: Google pub-7641565019577886 and pub-8609501543919728, Rubicon 25472, PubMatic 165691, Index Exchange 199221, AppNexus 11901, OpenX 540225743, TripleLift 11817, plus Amazon and Teads.
- Bhaskar: Google pub-3985955077200088, Rubicon 9144, AppNexus 8209 and 10726, PubMatic 69363, Index Exchange 187023, Teads 10948, OpenX 556580513, TripleLift 9979.
- JioHotstar: Google pub-4874685623693608 and pub-1184432201279164, Rubicon 21766 and 21768, Index Exchange 195834, PubMatic 159855, AppNexus 3153, OpenX resellers.

The raw captures are in `evidence/` and are quoted verbatim for the two contradictions. Verification is dated 13 December 2026. It answers only the programmatic question; it does not validate reach, floor or language.

## Audience arithmetic

The brief cell, women 25-34, is computed only to show what the data cannot do:

`18M x 0.38 (female) x 0.26 (25-34) = 1.78M`

This is valid only if gender and age are independent, which is rarely true for news audiences. The console labels it an illustration. No value is quoted as measured.

## Trust score

Trust starts at 100 for every row and loses points per issue on that row: critical 30, high 20, medium 10, low 5, floored at 0. The score is a communication device, not a statistical model. It answers one question for a planner: can I use this row without checking it first? Scores below 50 mean the row needs a seller confirmation before it is quoted. The lowest scores are Way2News app (35, five issues) and bhaskar.com (45, four issues). Roblox scores 95 because its only defect is the flat floor.

## Limits of this analysis

- Entity linking is name based. It merges the aliases visible in the file and nothing else. A missed alias would split a publisher, never merge two.
- Verification covers 6 of 16 rows and only the programmatic claim. Reach and floor remain unverified everywhere.
- Language corrections rely on public brand knowledge, not on a seller confirmation.
- The dataset has no dates, so "current" means the export as given.
- The 101% income sum is reported, not repaired, because repairing it would invent a bucket value.
