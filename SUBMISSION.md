# SpendOptix - Assignment Report

**Role:** Junior Product Manager, Planner Data Trust | **Audit Date:** 13 December 2026  
**Deliverables:** Cleaned inventory (`data/cleaned/inventory_clean.csv`), entity map (`data/cleaned/entity_map.csv`), issue register (`data/cleaned/issues.csv`), verbatim seller evidence (`evidence/`), pipeline (`scripts/clean_data.py`), and interactive Trust Console (`web/index.html`).

---

## 1. Key Insights & Top 5 Data Problems (Ranked by Planner Harm)

Auditing the 16-row export (`data/raw/inventory_raw.csv`) and audience split (`data/raw/audience_tv9hindi_raw.csv`) surfaced **47 distinct issues** (**4 critical, 20 high, 14 medium, 9 low**). Average row trust is **68.4/100** (lowest: Row 13 Way2News at **35**, Row 6 bhaskar.com at **45**). **9 of 16 rows** carry an identical flat **INR 60** floor, and **only 5 of 16** are backed by verified open-exchange seller records.

| Rank | Issue | Evidence in Dataset | Harm to Planner / Campaign | Fix in Cleaned File |
|---|---|---|---|---|
| **1** | **Non-additive reach across duplicate publisher rows** | 16 rows map to **11 publishers** (5 duplicate rows). Naive row sum is **1,059.8M**, vs. **866.7M** taking the largest surface per publisher — a **193.1M** overstatement. JioHotstar alone appears twice (330M mobile, 130.4M CTV). | Audience sizing and frequency caps fail before launch. Shortlisting two rows of one publisher promises unique reach that cannot exist. | Normalized `entity_id` & `canonical_name`; `entity_map.csv` tracks max vs. sum reach; duplicate rows flagged. |
| **2** | **Walled gardens listed as open DV360 inventory** | `facebook.com/ads.txt` explicitly bars open-exchange buying; `netflix.com/ads.txt` lists only `netflix.com, 1, DIRECT`; `whatsapp.com/ads.txt` returns HTTP 404. | Plans fail at activation after reach (e.g., Facebook 315M @ INR 80) has been promised to the client. | Added `verification` status; Rows 3, 4, and 5 marked `rejected` (contradicted) and excluded from planner results. |
| **3** | **Language labels contradict publishers & break filters** | Row 6 (`bhaskar.com`) is labelled *Marathi* (actually Hindi); Row 8 (`Zee News`) is labelled *Punjabi* (Hindi news brand); Row 13 has `"Telugu, Tamil, + Hindi"`; Row 14 says `"Multilingual"`. | Language is a planner's primary filter. Wrong labels silently hide valid Hindi inventory or misallocate regional budgets. | Parsed controlled `languages` array alongside `language_raw` + `language_corrected` flag so original export stays auditable. |
| **4** | **Mixed channel & device taxonomy + blended Web/mWeb** | Rows 1 & 13 mix `"Mobile OTT"` (platform) with `"App, OTT"` (environment). Seven rows use `"Web/mWeb"`, blending desktop and mobile with no split. | Mobile-only briefs cannot filter cleanly, and the true mobile share of Web/mWeb rows is unknown. | Separated `channel` (`App`, `Web`, `CTV`) and `device` (`Mobile`, `Connected TV`, `Mixed`); flagged blended rows. |
| **5** | **Orphaned, incomplete, and mathematically broken audience split** | `tv9hindi.com` (18M reach) has **no inventory row** (15/16 inventory rows have no audience data). Split is national-only (no UP cut), gives gender/age marginals only (no joint Women 25–34 cell), and **income buckets sum to 101.0%** (`4+12+27+33+25`). | The only publisher with demographic data cannot be bought, and the brief's target cell can only be guessed (`18M × 38% × 26% = 1.78M` assuming independence). | Linked audience to entity ID, flagged `101%` sum failure (`AUDIENCE-INCOME-SUM`), and surfaced missing geo/joint-cell warnings. |

**Assumptions:** Currency is INR and `floor_cpm_inr` is a gross CPM. Reach represents unique people, not households. Language corrections rely on each publisher's own brand and site. Entity linking uses name/domain matching. Verification reflects `ads.txt` / `app-ads.txt` files fetched on 13 Dec 2026.

---

## 2. Public Source Verification (3 Core Rows + 3 Contradicted Rows)

Direct HTTP GET requests were run against each publisher's authorized seller file and saved verbatim under `evidence/`.

| Row | Exported Claim | Public Source Read | Programmatic & Sellers Found | What the Row Gets Wrong |
|---|---|---|---|---|
| **9. `ndtv.com`** | Web display, English, 45M reach, INR 80 | `ndtv.com/ads.txt` (HTTP 200, 1,007 lines) | **Yes.** Google AdX (`pub-7641565019577886`, `pub-8609501543919728`), Rubicon `25472`, PubMatic `165691`, Index Exchange `199221`, AppNexus `11901`, OpenX, TripleLift, Amazon, Teads. | Lists English only (Row 11 NDTV App lists English, Hindi); unlinked from `ndtv.in` (Row 10) & NDTV App; no reach period/geo or seller/deal ID. |
| **6. `bhaskar.com`** | Web display, Marathi, 31.5M reach, INR 60 | `bhaskar.com/ads.txt` (HTTP 200, 1,089 lines) | **Yes.** Google (`pub-3985955077200088`), Rubicon `9144`, AppNexus `8209`/`10726`, PubMatic `69363`, Index Exchange `187023`, Teads `10948`, OpenX, TripleLift. | **Language is wrong** (Dainik Bhaskar is Hindi, not Marathi); unlinked from Row 7 (Dainik Bhaskar App); flat INR 60 default floor; blended Web/mWeb. |
| **1. `JioHotstar`** | Mobile app OTT video, Hindi/English, 330M, INR 218 | `jiohotstar.com/app-ads.txt` (HTTP 200, 1,234 lines; matches `hotstar.com`) | **Yes.** Google (`pub-4874685623693608`, `pub-1184432201279164`), Rubicon `21766`/`21768`, Index Exchange `195834` (DIRECT), plus PubMatic, AppNexus, OpenX (RESELLER). | Splits JioHotstar across Row 1 (Mobile) & Row 2 (CTV, 130.4M) with no de-duplication; mixes `"Mobile OTT"` and `"App, OTT"` taxonomy. |

*Additional falsification check:* Rows 3 (`facebook.com`), 4 (`whatsapp.com`), and 5 (`Netflix`) were also checked and **contradicted** — none allow open-exchange programmatic buying via DV360.

---

## 3. Product Thinking: Answering the Planner Brief (Half-Page)

**Brief:** *"Hindi news, mobile, Uttar Pradesh, women 25–34, floor under ₹100"*

1. **What the planner should see, in order:**
   - **Constraint Coverage Banner (First):** Immediately show 4/6 constraints are answerable in data (`Hindi`, `Mobile`, `News`, `Floor < ₹100`) and 2/6 are **missing** (`Uttar Pradesh` geo reach, `Women 25–34` joint demographic cell). Never fabricate a UP women 25–34 reach number.
   - **Ranked Shortlist (Next):** Seven rows pass Hindi + floor ≤ ₹100, but only **three credible Hindi news app rows** should lead: **Dainik Bhaskar App** (Row 7, 22.5M, ₹60, Trust 75), **Zee News App** (Row 8, 9M, ₹60, Trust 75 — surfaced *only* because language was corrected from Punjabi), and **NDTV App** (Row 11, 12.2M, ₹80, Trust 80). Utility/aggregator rows (`sarkariresult.com`, `dailyhunt.in`) appear lower with vertical warnings.
   - **Flagged / Excluded Section (Below):** `bhaskar.com` (Row 6, Trust 45) and `Way2News - Short News App` (Row 13, Trust 35) are shown separately with defect warnings; walled gardens (`facebook.com`) are excluded.
   - **Recommended Action:** Run a **2-cell DV360 test** on Dainik Bhaskar App + Zee News App (optionally NDTV App) with UP geo-targeting applied in-DSP, after confirming with sellers whether ₹60 is net/gross and open/PMP.
2. **Data the console still needs:** De-duplicated entity reach with period/geo/basis definitions; state & top-city reach splits; joint `gender × age` demographic cells tied to purchasable `entity_id`s; and seller/deal IDs with confirmed floor dates.

---

## 4. Bonus Tooling & Automation

- **`scripts/clean_data.py`**: Deterministic Python pipeline that parses raw CSVs, resolves publisher entities (`entity_map.csv`), normalizes channel/device/language taxonomies, scores row trust (`100` minus severity penalties), generates the 47-row `issues.csv` register, and exports JSON/JS bundles.
- **`web/index.html` (Planner Trust Console)**: Interactive dashboard visualizing reach inflation, verification breakdown, trust scores, live inventory filtering, slide-over row defect inspection, and planner brief simulation.

---

## 5. Where I used AI

An AI coding assistant was used only to implement the Planner Trust Console (`web/index.html`, `web/styles.css`, `web/app.js`). I specified the tabs, the fields, and the behaviour, and the assistant wrote the dashboard code that reads the pipeline output in `web/data/dataset.js` and `web/data/verification.js`.

The thinking and planning are mine: which data problems to rank, why each one hurts a planner, the assumptions, which rows to check against public seller files, and what the Hindi news brief should show, hide, or refuse to guess.
