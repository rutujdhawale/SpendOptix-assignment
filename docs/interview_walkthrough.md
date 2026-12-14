# Thirty minute walkthrough

A timed script for the live session. Open `web/index.html` before you join, on the Overview tab, at a browser zoom that shows the KPI row and the first finding without scrolling. Keep `SUBMISSION.md` open in a second window in case the conversation asks for the written answer.

Total: 30 minutes. Leave the last two minutes for their questions.

## 0:00 to 0:02, set the frame

Say: "The dataset has 16 rows and 11 publishers. I treated it as a planner would: what in here gets into a plan and then fails. I found five issues, fixed them in a cleaned file, checked six rows against the publishers' own seller files, and built this console so the reasoning is visible. I'll spend most of the time on the five issues and the Hindi news brief, and I'll leave time for the code and the verification."

Why: states the frame and the agenda, and signals that the console is evidence, not the deliverable.

## 0:02 to 0:06, the problem

Show the Overview KPI row. Point at two numbers.

- "1,059.8M is what the file totals if you add reach. 866.7M is what the largest surface per publisher totals. The 193.1M gap is five publishers counted more than once, including JioHotstar three times and NDTV three times."
- "Five rows have a verified seller file, eight have none, three contradict their own seller file. That is the buyability problem in one line."

Then the five findings list. Do not read all five. Say the ranking rule: "I ranked by what happens to a campaign, not by how many rows are affected. A walled garden fails at activation, after the client has approved. A language error usually stops a planner at the filter, where it is cheap."

## 0:06 to 0:14, the five issues

Spend roughly 90 seconds each, in order, with one concrete row as the example.

1. Reach double counting. Click Inventory, filter publisher Dainik Bhaskar. "31.5M and 22.5M are two surfaces of one publisher. A shortlist of JioHotstar, NDTV and Dainik Bhaskar reads 589.6M against 406.5M of largest surfaces."
2. Walled gardens. Open Verification, first three cards. Read the Facebook sentence from its own file. "Facebook says it cannot be bought programmatically through open exchanges. Netflix authorizes only `netflix.com, 1, DIRECT`. WhatsApp has no seller file, the URL returns 404."
3. Language. Back to Inventory, search `bhaskar`. "Labelled Marathi, but Dainik Bhaskar is a Hindi daily and bhaskar.com publishes Hindi. Zee News is labelled Punjabi. Way2News has a stray plus that breaks parsing. Dailyhunt says Multilingual, which is not targetable."
4. Taxonomy. Point at the CTV and mobile rows under JioHotstar. "Mobile OTT puts a device in the channel column. App, OTT puts a channel in the platform column. Web/mWeb blends desktop and mobile so the mobile share is unknown."
5. Audience. Go to Audience. "The only split is for tv9hindi.com, which is not in inventory. No state cut, so Uttar Pradesh cannot be sized. Gender and age are marginals, so women 25-34 is a multiplication, 1.78M, not a measurement. Income sums to 101%."

Close the section: "The cleaned file carries every row, a derived column for each correction, and 47 issues with severity, impact and a fix. Nothing was overwritten."

## 0:14 to 0:19, the cleaned file and the logic

Open `data/cleaned/inventory_clean.csv` or the Issues tab. Show three columns and one issue.

- `effective_languages` next to `language_raw`, with `language_corrected` true on rows 6 and 8.
- `entity_id` and `recommended_reach_m` so a planner never adds two surfaces by accident.
- `issue_codes`, `trust_score` and `verification`.

Say: "Trust is 100 minus 30 for critical, 20 for high, 10 for medium, 5 for low, floored at zero. It is a filter aid, not a model. With 16 rows and no delivery history, anything learned would be overfit. It becomes a model when we have activation feedback."

If asked about the code: `python scripts/clean_data.py` regenerates everything in under a second, and `python -m unittest discover -s tests -v` runs 22 tests against the real pipeline. Mention the invariant that a row which cannot be bought never appears in planner results.

## 0:19 to 0:24, verification method

Show the Verification tab and one evidence file, for example `evidence/ads_ndtv.txt`.

- "I read the seller files directly, saved them verbatim, and recorded the HTTP status and the line references. NDTV lists Google, Rubicon, PubMatic, Index Exchange, AppNexus, OpenX and TripleLift. Bhaskar and JioHotstar are similar."
- "The negative checks matter more. Facebook's own file says no open exchange programmatic. Netflix has one line, itself. WhatsApp has no file. Those three look like normal inventory with normal floors, which is why they are dangerous."
- "The check answers one question: can this be bought programmatically. It does not validate reach, floor or language. Verification is dated 13 December 2026 and the captures are in the repo."

If asked how long it took: about 20 minutes for six rows, including saving the files. Name the limitation before they find it.

## 0:24 to 0:28, the Hindi news brief

Go to Planner brief. Read the brief aloud, then show the result.

- "Hindi, news, mobile, Uttar Pradesh, women 25-34, floor under 100. Two of those five cannot be answered by this data: there is no state cut and no joint gender by age cell. So the honest answer is a shortlist plus a named test, not a single recommendation."
- Five clean rows survive with scores 90, 90, 82, 57 and 55: Dainik Bhaskar, Zee News, NDTV, sarkariresult.com and Dailyhunt. Two are flagged: bhaskar.com and Way2News, both because of the language label, not because of reach.
- "If I had to put one line in front of the client it would be the Dainik Bhaskar app at INR 60 CPM and 22.5M, because it is the largest clean Hindi news app under the floor. The NDTV app at INR 80 CPM and 12.2M is the second line. The flat INR 60 floor, which nine rows share, needs confirming before it goes in a deck. tv9hindi is out because it has no inventory row."
- "The plan needs a test: run the two lines for two weeks, pull the DV360 gender and age breakdown, and use the observed female 25-34 share to replace the 1.78M estimate. Until then, no client facing number for that cell."

If they push for one answer: "I would not sign a single row for a women 25-34 promise on this data. I would sign the two line test, and I would ask the seller for a state cut before the next flight."

## 0:28 to 0:30, close on what changes

- "Four questions to the seller: a unique reach per publisher with period and geography, a state cut for the news apps, a joint gender by age table, and written confirmation of the buying path for the three walled rows."
- "On the product side, the next build is the trust layer: entity ids, a buying path field, split channel and device, a controlled language list, and a visible issue count. More publishers before that would make the problem worse."

Stop. Do not fill the silence. Let them ask.

## Handling interruptions

- If they ask "why not just clean the data and move on": the cleaned file is there, but a clean file without a buying path field still lets a planner pick Facebook. The schema has to change, not only the values.
- If they challenge the trust score: agree it is arbitrary, explain the choice, and say what would replace it once delivery data exists.
- If they ask about the 101%: "I did not repair it. Repairing means choosing a bucket to change, which is inventing a number. I flagged it and named the check the seller should run."
- If they ask about cost or effort: estimate the trust layer at two to three weeks for one engineer plus seller conversations, and the state and joint audience data as a partnership dependency measured in weeks, not days.
