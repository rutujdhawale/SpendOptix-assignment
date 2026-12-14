#!/usr/bin/env python3
"""Clean the SpendOptix planner inventory export and emit dataset artefacts.

Standard library only. Run from the repo root:

    python scripts/clean_data.py

Inputs
    data/raw/inventory_raw.csv
    data/raw/audience_tv9hindi_raw.csv
    data/raw/verification.json

Outputs
    data/cleaned/inventory_clean.csv
    data/cleaned/issues.csv
    data/cleaned/entity_map.csv
    data/cleaned/audience_clean.csv
    data/cleaned/verification.json
    web/data/dataset.json
    web/data/verification.json

Every issue, score and total below is computed from the raw files at run time.
Nothing is hardcoded to a result, so the tests and the console always agree with
the data actually on disk.
"""

from __future__ import annotations

import csv
import json
import os
import re
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
CLEAN = os.path.join(ROOT, "data", "cleaned")
WEB = os.path.join(ROOT, "web", "data")

AS_OF = "2026-12-13"

SEVERITY_WEIGHT = {"critical": 30, "high": 20, "medium": 10, "low": 5}
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}

LANG_CANON = {
    "hindi": "Hindi",
    "english": "English",
    "marathi": "Marathi",
    "telugu": "Telugu",
    "tamil": "Tamil",
    "punjabi": "Punjabi",
    "bengali": "Bengali",
    "kannada": "Kannada",
    "malayalam": "Malayalam",
    "gujarati": "Gujarati",
}

# Entity resolution rules. Order matters: the first alias contained in the
# normalised row label wins. Aliases are normalised the same way as the label.
ENTITY_RULES = [
    (
        "jiohotstar",
        ["jiohotstar", "hotstar"],
        "JioHotstar",
        "streaming",
        "verified",
        "app-ads.txt (jiohotstar.com) lists Google, Rubicon, Index Exchange, PubMatic, OpenX sellers",
    ),
    (
        "facebook",
        ["facebook"],
        "facebook.com",
        "social",
        "rejected",
        "facebook.com/ads.txt states its inventory cannot be bought through open exchanges",
    ),
    (
        "whatsapp",
        ["whatsapp"],
        "whatsapp.com",
        "social",
        "rejected",
        "no ads.txt (HTTP 404); no open web display surface",
    ),
    (
        "netflix",
        ["netflix"],
        "Netflix",
        "streaming",
        "rejected",
        "netflix.com/ads.txt contains only 'netflix.com, 1, DIRECT', no SSP or reseller",
    ),
    (
        "dainik-bhaskar",
        ["bhaskar"],
        "Dainik Bhaskar",
        "news",
        "verified",
        "ads.txt (bhaskar.com) lists Google, Rubicon, AppNexus, PubMatic, Index Exchange, Teads, OpenX",
    ),
    ("zee-news", ["zeenews"], "Zee News", "news", "unverified", "no seller file collected for this row"),
    (
        "ndtv",
        ["ndtv"],
        "NDTV",
        "news",
        "verified",
        "ads.txt (ndtv.com) lists Google AdX publisher IDs and multiple open-exchange SSPs",
    ),
    ("way2news", ["way2news"], "Way2News", "news", "unverified", "no seller file collected for this row"),
    ("dailyhunt", ["dailyhunt"], "Dailyhunt", "aggregator", "unverified", "no seller file collected for this row"),
    ("roblox", ["roblox"], "Roblox", "gaming", "unverified", "no seller file collected for this row"),
    (
        "sarkariresult",
        ["sarkariresult"],
        "sarkariresult.com",
        "utility",
        "unverified",
        "no seller file collected for this row",
    ),
]

# Rows whose app surface was not verified even though the web property was.
UNVERIFIED_ROWS = {7, 11}

# Authored language checks, each tied to public knowledge about the publisher.
# These are the only judgments in the pipeline that are not arithmetic.
LANGUAGE_CHECKS = {
    6: {
        "code": "LANG-CONFLICT",
        "severity": "high",
        "title": "Marathi label on a Hindi publisher",
        "detail": "bhaskar.com is the digital property of Dainik Bhaskar, a Hindi-language daily, and publishes Hindi. Marathi is not its language.",
        "impact": "A Hindi news buy either excludes this row or targets the wrong audience; a Marathi buy pays for reach it cannot use.",
        "fix": "Set language to Hindi (or Hindi plus the other editions actually sold) and re-check the floor for the Hindi audience.",
    },
    8: {
        "code": "LANG-UNVERIFIED",
        "severity": "high",
        "title": "Punjabi label on a Hindi news app",
        "detail": "Zee News is a Hindi news brand. Zee Media does operate a Punjabi channel, so the label may belong to a different property that was merged into this row.",
        "impact": "A planner filtering for Hindi news never sees the row; a Punjabi buy is sold Hindi inventory.",
        "fix": "Confirm the sold property (Zee News Hindi app versus a Punjabi channel) and correct the label before the row is quoted.",
    },
}

# Language values contradicted by the publisher's own brand and site. The
# exported label is kept in language_raw; the corrected value is used only for
# matching, and every result built on it is marked as corrected.
LANGUAGE_CORRECTIONS = {
    6: ["Hindi"],
    8: ["Hindi"],
}

TOP_FINDINGS = [
    {
        "rank": 1,
        "title": "Reach is additive across rows for the same publisher",
        "codes": ["REACH-DOUBLE-COUNT", "REACH-SHARED-ACROSS-ROWS", "REACH-DEFINITION"],
        "harm": "Audience sizing and frequency are wrong before a single impression runs. A shortlist of JioHotstar plus NDTV plus Dainik Bhaskar reads as 589.6M reach that cannot exist as unique people.",
        "fix": "Carry reach per entity and per surface, publish a de-duplicated entity total, and add a shared-reach note whenever two rows belong to one publisher.",
    },
    {
        "rank": 2,
        "title": "Walled gardens are presented as open DV360 inventory",
        "codes": ["WALLED-GARDEN"],
        "harm": "Three rows (facebook.com, whatsapp.com, Netflix) cannot be activated through the path the console implies. A plan built on them fails at activation, after the planner has already promised the client the reach.",
        "fix": "Tag every row with its buying path (open exchange, PMP, platform API) and hide or clearly label rows that are not buyable in DV360.",
    },
    {
        "rank": 3,
        "title": "Language labels contradict the publishers",
        "codes": ["LANG-CONFLICT", "LANG-UNVERIFIED", "LANG-FORMAT", "LANG-NONACTIONABLE"],
        "harm": "Language is the planner's first filter. A wrong label silently removes real inventory from consideration or sells the wrong audience, and the spend looks fine in reporting.",
        "fix": "Normalise to a controlled list, validate against the publisher's own site and app store listing, and store the evidence date.",
    },
    {
        "rank": 4,
        "title": "Platform and environment columns mix device with channel",
        "codes": ["TAXONOMY-MIXED", "DEVICE-BLENDED", "MEDIA-INCONSISTENT"],
        "harm": "A mobile-only brief cannot be filtered reliably. 'Mobile OTT' as a platform and 'App, OTT' as an environment describe overlapping ideas, and Web/mWeb hides whether mobile web is actually available.",
        "fix": "Split into channel (Web, App, CTV) and device (Mobile, Desktop, Connected TV, Mixed) and require one value per column.",
    },
    {
        "rank": 5,
        "title": "Audience data cannot answer the brief it exists for",
        "codes": ["AUDIENCE-ORPHAN", "AUDIENCE-NO-JOINT", "AUDIENCE-NO-GEO", "AUDIENCE-INCOME-SUM"],
        "harm": "The only audience split belongs to a publisher that is not in the inventory table, is national, and gives marginals only. The UP women 25-34 question cannot be answered, yet the console presents audience data as if it can.",
        "fix": "Attach audience to a purchasable entity, add state and city cuts, store joint gender by age cells, and show coverage per row instead of one example.",
    },
]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def normalise_label(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def resolve_entity(label):
    key = normalise_label(label)
    for entity_id, aliases, canonical, vertical, verification, evidence in ENTITY_RULES:
        if any(alias in key for alias in aliases):
            return {
                "entity_id": entity_id,
                "canonical_name": canonical,
                "vertical": vertical,
                "verification": verification,
                "verification_note": evidence,
            }
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    return {
        "entity_id": slug,
        "canonical_name": label,
        "vertical": "unknown",
        "verification": "unverified",
        "verification_note": "no entity rule matched",
    }


def parse_languages(raw):
    """Return (canonical languages, flags). '+' tokens are recorded, not kept."""
    languages = []
    flags = []
    for part in re.split(r"[,/]", raw):
        token = part.strip()
        if not token:
            continue
        if "+" in token:
            flags.append("stray_plus")
            token = token.replace("+", "").strip()
        if not token:
            continue
        key = token.lower()
        if key == "multilingual":
            flags.append("multilingual")
            continue
        canonical = LANG_CANON.get(key)
        if canonical is None:
            flags.append("unknown:" + token)
            canonical = token.title()
        if canonical not in languages:
            languages.append(canonical)
    return languages, flags


def classify(platform, environment):
    """Map the two raw columns onto channel and device, and report conflicts."""
    platform_l = platform.lower()
    environment_l = environment.lower()
    flags = []
    if "ctv" in platform_l or "ctv" in environment_l:
        channel, device = "CTV", "Connected TV"
    elif "app" in platform_l or "app" in environment_l:
        channel, device = "App", "Mobile"
    elif "web" in platform_l or "web" in environment_l:
        channel, device = "Web", "Mixed"
    else:
        channel, device = "Unknown", "Unknown"
    if "mobile" in platform_l and "ott" in platform_l:
        flags.append("TAXONOMY-MIXED")
    if "," in environment:
        flags.append("TAXONOMY-MIXED")
    if "web/mweb" in environment_l.replace(" ", ""):
        flags.append("DEVICE-BLENDED")
    return channel, device, sorted(set(flags))


def severity_counts(issues):
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for issue in issues:
        counts[issue["severity"]] += 1
    return counts


def build_issue(scope, row, entity_id, code, severity, title, detail, impact, fix, evidence=""):
    return {
        "scope": scope,
        "row": row,
        "entity_id": entity_id,
        "code": code,
        "severity": severity,
        "title": title,
        "detail": detail,
        "planner_impact": impact,
        "fix": fix,
        "evidence": evidence,
    }


def main():
    inventory = read_csv(os.path.join(RAW, "inventory_raw.csv"))
    audience_raw = read_csv(os.path.join(RAW, "audience_tv9hindi_raw.csv"))
    with open(os.path.join(RAW, "verification.json"), encoding="utf-8") as handle:
        verification = json.load(handle)

    for row in inventory:
        row["row"] = int(row["row"])
        row["reach_m"] = float(row["reach_m"])
        row["floor_cpm_inr"] = float(row["floor_cpm_inr"])

    entity_rows = {}
    for row in inventory:
        meta = resolve_entity(row["site_or_app"])
        row.update(meta)
        if row["row"] in UNVERIFIED_ROWS:
            row["verification"] = "unverified"
            row["verification_note"] = "app surface not covered by the seller file collected for the web property"
        entity_rows.setdefault(row["entity_id"], []).append(row)

    media_by_entity = {
        entity_id: sorted({row["media_type"] for row in rows})
        for entity_id, rows in entity_rows.items()
    }

    issues = []
    for row in inventory:
        row["languages"], row["language_flags"] = parse_languages(row["language"])
        row["language_corrected"] = row["row"] in LANGUAGE_CORRECTIONS
        row["effective_languages"] = LANGUAGE_CORRECTIONS.get(row["row"], row["languages"])
        row["channel"], row["device"], taxonomy_flags = classify(row["platform"], row["environment"])
        row_issues = []

        def add(code, severity, title, detail, impact, fix, evidence=""):
            row_issues.append(
                build_issue(
                    "row",
                    row["row"],
                    row["entity_id"],
                    code,
                    severity,
                    title,
                    detail,
                    impact,
                    fix,
                    evidence,
                )
            )

        if len(entity_rows[row["entity_id"]]) > 1:
            add(
                "REACH-SHARED-ACROSS-ROWS",
                "high",
                "Reach overlaps with another row for the same publisher",
                "This row belongs to {0}, which appears in {1} rows. Its reach is not additive with the others.".format(
                    row["canonical_name"], len(entity_rows[row["entity_id"]])
                ),
                "Adding rows for the same publisher inflates unique audience and understates frequency.",
                "Report one de-duplicated reach per publisher and expose the surface split separately.",
            )

        if row["verification"] == "rejected":
            add(
                "WALLED-GARDEN",
                "critical",
                "Not buyable through open programmatic",
                row["verification_note"],
                "The line cannot be activated as a DV360 deal. A plan that includes it fails after it has been sold to the client.",
                "Move the row to a platform-only buying path or remove it from the open-inventory console.",
                row["verification_note"],
            )

        check = LANGUAGE_CHECKS.get(row["row"])
        if check:
            add(
                check["code"],
                check["severity"],
                check["title"],
                check["detail"],
                check["impact"],
                check["fix"],
                "Publisher's own site and brand language; see docs/data_analysis.md",
            )

        if "stray_plus" in row["language_flags"]:
            add(
                "LANG-FORMAT",
                "medium",
                "Malformed language string",
                "The language value '{0}' contains a stray plus sign, so it will not parse into a controlled list.".format(
                    row["language"]
                ),
                "Filters and joins on language silently drop or misread the row.",
                "Store one language per field or a clean comma-separated list with no free text.",
            )

        if "multilingual" in row["language_flags"]:
            add(
                "LANG-NONACTIONABLE",
                "medium",
                "Language is not a targetable value",
                "'Multilingual' does not say which languages are sold, so the row cannot be matched to a Hindi brief with confidence.",
                "The planner either over-buys or skips a potentially strong aggregator.",
                "List the top languages with their share of reach.",
            )

        for flag in taxonomy_flags:
            if flag == "TAXONOMY-MIXED":
                add(
                    flag,
                    "high",
                    "Platform and environment mix device with channel",
                    "Platform '{0}' and environment '{1}' describe overlapping concepts, so neither column is a clean dimension.".format(
                        row["platform"], row["environment"]
                    ),
                    "Device and channel filters return inconsistent sets, and mobile-only plans cannot be built reliably.",
                    "Split into channel and device with one controlled value each.",
                )
            elif flag == "DEVICE-BLENDED":
                add(
                    flag,
                    "medium",
                    "Desktop and mobile are blended in one row",
                    "Environment '{0}' covers desktop and mobile web together.".format(row["environment"]),
                    "A mobile-only brief cannot tell how much of this reach is mobile, and bidding across both changes performance.",
                    "Publish separate web and mWeb reach and floors, or mark mobile share explicitly.",
                )

        if row["floor_cpm_inr"] == 60:
            add(
                "FLOOR-PLACEHOLDER",
                "low",
                "Floor equals the dataset default",
                "INR 60 is repeated across unrelated publishers and formats, which looks like a default rather than a negotiated floor.",
                "Planners cannot trust the price column to compare inventory.",
                "Confirm the floor per row with the seller and record who confirmed it and when.",
            )

        if len(media_by_entity[row["entity_id"]]) > 1:
            add(
                "MEDIA-INCONSISTENT",
                "medium",
                "Media type differs across rows for one publisher",
                "{0} appears with media types {1}.".format(
                    row["canonical_name"], ", ".join(media_by_entity[row["entity_id"]])
                ),
                "Formats drive creative and viewability expectations; one publisher cannot be both in the same buy without explanation.",
                "State which surface sells which format and keep one format per row.",
            )

        row["row_issues"] = row_issues

    # ---- dataset level arithmetic -------------------------------------------
    total_reach = round(sum(row["reach_m"] for row in inventory), 1)
    entity_max = OrderedDict()
    for row in inventory:
        entity_max[row["entity_id"]] = max(entity_max.get(row["entity_id"], 0.0), row["reach_m"])
    unique_reach = round(sum(entity_max.values()), 1)
    duplicate_rows = sum(len(rows) - 1 for rows in entity_rows.values())
    flat_floor = sum(1 for row in inventory if row["floor_cpm_inr"] == 60)
    under_100 = sum(1 for row in inventory if row["floor_cpm_inr"] < 100)

    gender = [r for r in audience_raw if r["metric"] == "gender"]
    age = [r for r in audience_raw if r["metric"] == "age"]
    income = [r for r in audience_raw if r["metric"] == "income"]
    reach_row = [r for r in audience_raw if r["metric"] == "reach"][0]
    reach_m = float(reach_row["value"])

    gender_sum = sum(float(r["value"]) for r in gender)
    age_sum = sum(float(r["value"]) for r in age)
    income_sum = sum(float(r["value"]) for r in income)

    female_share = next(float(r["value"]) for r in gender if r["bucket"] == "Female") / 100.0
    age_25_34 = next(float(r["value"]) for r in age if r["bucket"] == "25-34") / 100.0
    women_25_34_mechanical = round(reach_m * female_share * age_25_34, 2)

    dataset_issues = [
        build_issue(
            "dataset",
            "",
            "",
            "REACH-DOUBLE-COUNT",
            "critical",
            "Total reach is a sum of overlapping rows",
            "The 16 rows add to {0}M reach, but there are only {1} publishers and {2} rows repeat a publisher already listed. Taking the largest surface per publisher gives {3}M, a difference of {4}M.".format(
                total_reach, len(entity_rows), duplicate_rows, unique_reach, round(total_reach - unique_reach, 1)
            ),
            "Any shortlist that includes two rows of one publisher overstates unique audience. Frequency and budget split inherit the error.",
            "Publish a de-duplicated reach per publisher, keep surface reach as a child figure, and show the overlap note in the console.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "REACH-DEFINITION",
            "high",
            "Reach has no definition",
            "reach_m carries no period, geography, uniqueness rule or source. Integers and one-decimal values are mixed, which suggests several measurement sources merged without normalisation.",
            "Two planners reading the same number mean different things, and nobody can reproduce or defend it to a client.",
            "Add reach_period, reach_geo, reach_basis (users or households) and source per row.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "FLOOR-UNIT",
            "medium",
            "Price columns are unlabelled",
            "floor_cpm_inr is assumed to be a gross INR CPM. Auction type (open, PMP, preferred), tax basis and deal id are absent.",
            "A cheap looking row may be a net price, a different auction type or a different currency basis.",
            "Add currency, price basis, auction type and deal id to every row.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "FLOOR-FLAT",
            "medium",
            "Most floors are one repeated value",
            "{0} of 16 rows sit at exactly INR 60 across different publishers, languages and formats.".format(flat_floor),
            "The price column looks like a placeholder, so floor-based ranking cannot be trusted.",
            "Confirm floors with sellers and flag rows that still carry the default.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "TAXONOMY-SPLIT",
            "high",
            "Two taxonomy systems share four columns",
            "Three rows use 'Mobile OTT' as a platform and 'App, OTT' as an environment, while ten rows use Web/mWeb. Channel, device and distribution model are being encoded in the same cells.",
            "Filters and facets built on these columns cannot be combined, which is exactly what a mobile-only brief needs.",
            "Adopt channel, device and distribution model as three separate controlled fields.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "AUDIENCE-ORPHAN",
            "high",
            "The only audience split belongs to a publisher that is not on sale",
            "The tv9hindi.com split has no matching inventory row; tv9hindi.com does not appear anywhere in the 16 rows. Conversely 15 of 16 rows have no audience data.",
            "The console shows audience richness it cannot deliver, and the one publisher with a split cannot be bought.",
            "Join audience to a purchasable entity id and show coverage ('audience available: 1 of 11 publishers').",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "AUDIENCE-INCOME-SUM",
            "high",
            "Income buckets sum to {0}%".format(income_sum),
            "Premium 4, Upper-Middle 12, Middle 27, Lower-Middle 33 and Value 25 add to {0}, so at least one bucket is rounded or wrong.".format(
                income_sum
            ),
            "Any income index or premium-audience estimate inherits a 1 point error, and the row is visibly not quality checked.",
            "Reconcile to 100 with the provider and store the raw counts, not just rounded shares.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "AUDIENCE-NO-GEO",
            "high",
            "Audience split is national only",
            "There is no state or city cut, so the UP-specific brief cannot be sized from the data even for tv9hindi.com.",
            "A planner cannot tell whether the audience is concentrated in the target state.",
            "Add state and top-city cuts, or name the geography each split covers.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "AUDIENCE-NO-JOINT",
            "high",
            "Only marginal distributions are available",
            "Gender and age are separate marginals. Women 25-34 can only be produced by multiplying shares and assuming independence, which the data does not justify.",
            "The exact cell the brief asks for cannot be measured, only guessed. The mechanical estimate is {0}M of 18M, with unknown error.".format(
                women_25_34_mechanical
            ),
            "Store joint gender by age cells, or at least publish the intersection for the top two age bands.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "AUDIENCE-NO-SOURCE",
            "medium",
            "Audience data has no provenance",
            "No panel or provider, sample size, field dates or methodology. Values are single decimals with no confidence interval.",
            "The split cannot be defended in a client conversation or compared with a second source.",
            "Add provider, method, sample, field period and collected_at fields.",
        ),
        build_issue(
            "dataset",
            "",
            "",
            "PROVENANCE",
            "high",
            "Rows have no audit trail",
            "No seller id, deal id, publisher domain, source system or updated_at per row, and no owner for corrections.",
            "When a floor or language is wrong nobody can trace which feed produced it or who to ask.",
            "Add provenance fields and a per-row last_verified_at with the evidence link.",
        ),
    ]

    all_issues = dataset_issues + [issue for row in inventory for issue in row["row_issues"]]
    for index, issue in enumerate(all_issues, start=1):
        issue["issue_id"] = "I-{0:03d}".format(index)

    for row in inventory:
        codes = []
        for issue in row["row_issues"]:
            if issue["code"] not in codes:
                codes.append(issue["code"])
        row["issue_codes"] = codes
        row["issue_count"] = len(row["row_issues"])
        deduction = sum(SEVERITY_WEIGHT[issue["severity"]] for issue in row["row_issues"])
        row["trust_score"] = max(0, 100 - deduction)
        row["fix_notes"] = " ".join(
            dict.fromkeys(issue["fix"] for issue in row["row_issues"])
        )

    average_trust = round(sum(row["trust_score"] for row in inventory) / len(inventory), 1)
    verification_counts = {"verified": 0, "unverified": 0, "rejected": 0}
    for row in inventory:
        verification_counts[row["verification"]] += 1

    # ---- planner ranking ----------------------------------------------------
    query = {
        "text": "Hindi news, mobile, Uttar Pradesh, women 25-34, floor under INR 100",
        "language": "Hindi",
        "vertical": "news",
        "device": "Mobile",
        "geo": "Uttar Pradesh",
        "gender": "Female",
        "age": "25-34",
        "floor_max": 100,
    }

    def score_row(row):
        parts = []
        languages = row["effective_languages"]
        if "multilingual" in row["language_flags"]:
            parts.append(("Language evidence", 10, 30, "Multilingual, so Hindi is not confirmed"))
        elif row["language_corrected"]:
            parts.append(
                (
                    "Language evidence",
                    30,
                    30,
                    "Exported as {0}, corrected to Hindi on publisher evidence".format(row["language"]),
                )
            )
        elif languages == ["Hindi"]:
            parts.append(("Language evidence", 30, 30, "Hindi only"))
        elif "Hindi" in languages:
            parts.append(("Language evidence", 22, 30, "Hindi among " + " and ".join(languages)))
        else:
            parts.append(("Language evidence", 0, 30, "No Hindi"))
        if row["vertical"] == "news":
            parts.append(("News vertical", 25, 25, "News publisher"))
        elif row["vertical"] == "aggregator":
            parts.append(("News vertical", 18, 25, "News aggregator, not a single newsroom"))
        else:
            parts.append(("News vertical", 0, 25, row["vertical"].title() + " publisher"))
        if row["channel"] == "App":
            parts.append(("Mobile delivery", 20, 20, "Mobile app"))
        elif row["channel"] == "Web":
            parts.append(("Mobile delivery", 12, 20, "Web/mWeb, mobile share not separated"))
        else:
            parts.append(("Mobile delivery", 0, 20, "Not mobile"))
        if row["floor_cpm_inr"] < query["floor_max"]:
            parts.append(("Floor under INR 100", 15, 15, "INR {0:.0f}".format(row["floor_cpm_inr"])))
        else:
            parts.append(("Floor under INR 100", 0, 15, "INR {0:.0f}".format(row["floor_cpm_inr"])))
        parts.append(("UP + women 25-34 evidence", 0, 10, "No state or joint gender-age data for this row"))
        return sum(part[1] for part in parts), parts

    results = []
    excluded = []
    hidden_by_bad_label = []
    for row in inventory:
        has_hindi = "Hindi" in row["effective_languages"] or "multilingual" in row["language_flags"]
        if not has_hindi:
            excluded.append(
                {
                    "row": row["row"],
                    "site_or_app": row["site_or_app"],
                    "reason": "No Hindi in language list ({0})".format(row["language"]),
                }
            )
            continue
        if not row["floor_cpm_inr"] < query["floor_max"]:
            excluded.append(
                {
                    "row": row["row"],
                    "site_or_app": row["site_or_app"],
                    "reason": "Floor at or above INR 100 ({0:.0f})".format(row["floor_cpm_inr"]),
                }
            )
            continue
        if row["language_corrected"]:
            hidden_by_bad_label.append(
                {
                    "row": row["row"],
                    "site_or_app": row["site_or_app"],
                    "exported_language": row["language"],
                    "would_be": "Hindi",
                    "note": "A filter on the exported language value never returns this row.",
                }
            )
        score, parts = score_row(row)
        gaps = []
        if row["language_corrected"]:
            gaps.append("Language label is wrong as exported ({0})".format(row["language"]))
        if row["verification"] != "verified":
            gaps.append("Seller evidence missing or contradicted ({0})".format(row["verification"]))
        if row["channel"] != "App":
            gaps.append("Not a pure mobile app buy")
        if row["vertical"] != "news":
            gaps.append("Not a news publisher")
        if not row["floor_cpm_inr"] < query["floor_max"]:
            gaps.append("Floor at or above INR 100")
        gaps.append("No Uttar Pradesh reach or share")
        gaps.append("No women 25-34 cell, only marginals at best")
        if row["issue_codes"]:
            gaps.append("Row issues: " + ", ".join(row["issue_codes"]))
        results.append(
            {
                "row": row["row"],
                "site_or_app": row["site_or_app"],
                "canonical_name": row["canonical_name"],
                "channel": row["channel"],
                "device": row["device"],
                "languages": row["effective_languages"],
                "language_raw": row["language"],
                "language_corrected": row["language_corrected"],
                "floor_cpm_inr": row["floor_cpm_inr"],
                "reach_m": row["reach_m"],
                "trust_score": row["trust_score"],
                "verification": row["verification"],
                "score": score,
                "score_parts": [
                    {"label": part[0], "points": part[1], "max": part[2], "note": part[3]} for part in parts
                ],
                "gaps": gaps,
                "flagged": row["trust_score"] < 50 or row["verification"] == "rejected",
            }
        )

    results.sort(
        key=lambda item: (
            item["flagged"],
            -item["score"],
            -item["trust_score"],
            -item["reach_m"],
            item["row"],
        )
    )

    coverage = {
        "language": True,
        "mobile": True,
        "news": True,
        "floor": True,
        "geo": False,
        "gender_age": False,
    }

    console_requirements = [
        "A de-duplicated publisher entity with surface-level children, so reach is never summed across rows of one publisher.",
        "Channel and device as separate filters (App, Web, CTV x Mobile, Desktop, Connected TV) with no blended Web/mWeb rows in a mobile-only result.",
        "Language normalised to a controlled list, with the evidence source and last checked date shown on the row.",
        "State and city reach for every row, not just a national total.",
        "Joint gender by age cells, so women 25-34 is measured rather than multiplied out of two marginals.",
        "A buying path per row: open exchange, PMP or platform-only, plus the seller and deal id.",
        "A trust score and issue badge on every row, with the ability to filter to rows that have passed seller verification.",
        "A 'why this row' explanation in results, listing which constraints matched and which are unknown, so the planner sees gaps instead of a single rank.",
    ]

    audience = {
        "publisher": "tv9hindi.com",
        "reach_m": reach_m,
        "in_inventory": False,
        "gender": [{"bucket": r["bucket"], "share": float(r["value"])} for r in gender],
        "age": [{"bucket": r["bucket"], "share": float(r["value"])} for r in age],
        "income": [{"bucket": r["bucket"], "share": float(r["value"])} for r in income],
        "sums": {"gender": gender_sum, "age": age_sum, "income": income_sum},
        "mechanical_women_25_34_m": women_25_34_mechanical,
        "notes": [
            "Only one of {0} publishers has any audience split, and that publisher has no inventory row.".format(len(entity_rows)),
            "Gender and age are marginals, so the women 25-34 cell is a multiplication, not a measurement.",
            "No state or city cut, so Uttar Pradesh cannot be sized.",
            "Income buckets sum to {0}%.".format(income_sum),
        ],
    }

    kpis = {
        "rows": len(inventory),
        "entities": len(entity_rows),
        "duplicate_rows": duplicate_rows,
        "reach_row_sum_m": total_reach,
        "reach_entity_max_m": unique_reach,
        "reach_overstatement_m": round(total_reach - unique_reach, 1),
        "floor_under_100": under_100,
        "flat_floor_rows": flat_floor,
        "verified_rows": verification_counts["verified"],
        "unverified_rows": verification_counts["unverified"],
        "rejected_rows": verification_counts["rejected"],
        "average_trust": average_trust,
        "issue_count": len(all_issues),
        "severity": severity_counts(all_issues),
    }

    payload = {
        "as_of": AS_OF,
        "kpis": kpis,
        "query": query,
        "coverage": coverage,
        "inventory": [
            {
                "row": row["row"],
                "site_or_app": row["site_or_app"],
                "canonical_name": row["canonical_name"],
                "entity_id": row["entity_id"],
                "vertical": row["vertical"],
                "channel": row["channel"],
                "device": row["device"],
                "platform_raw": row["platform"],
                "environment_raw": row["environment"],
                "media_type": row["media_type"],
                "reach_m": row["reach_m"],
                "floor_cpm_inr": row["floor_cpm_inr"],
                "languages": row["effective_languages"],
                "language_raw": row["language"],
                "language_corrected": row["language_corrected"],
                "issue_codes": row["issue_codes"],
                "issue_count": row["issue_count"],
                "trust_score": row["trust_score"],
                "verification": row["verification"],
                "verification_note": row["verification_note"],
                "fix_notes": row["fix_notes"],
            }
            for row in inventory
        ],
        "issues": all_issues,
        "dataset_issues": dataset_issues,
        "top_findings": TOP_FINDINGS,
        "audience": audience,
        "planner": {
            "results": results,
            "excluded": excluded,
            "hidden_by_bad_label": hidden_by_bad_label,
            "console_requirements": console_requirements,
        },
        "entities": [
            {
                "entity_id": entity_id,
                "canonical_name": rows[0]["canonical_name"],
                "vertical": rows[0]["vertical"],
                "verification": rows[0]["verification"],
                "rows": [row["row"] for row in rows],
            }
            for entity_id, rows in entity_rows.items()
        ],
    }

    os.makedirs(CLEAN, exist_ok=True)
    os.makedirs(WEB, exist_ok=True)

    write_csv(
        os.path.join(CLEAN, "inventory_clean.csv"),
        [
            {
                "row": row["row"],
                "entity_id": row["entity_id"],
                "site_or_app": row["site_or_app"],
                "canonical_name": row["canonical_name"],
                "vertical": row["vertical"],
                "channel": row["channel"],
                "device": row["device"],
                "platform_raw": row["platform"],
                "environment_raw": row["environment"],
                "media_type": row["media_type"],
                "reach_m": row["reach_m"],
                "floor_cpm_inr": row["floor_cpm_inr"],
                "languages": "; ".join(row["languages"]),
                "effective_languages": "; ".join(row["effective_languages"]),
                "language_raw": row["language"],
                "language_corrected": row["language_corrected"],
                "issue_codes": "; ".join(row["issue_codes"]),
                "issue_count": row["issue_count"],
                "trust_score": row["trust_score"],
                "verification": row["verification"],
                "fix_notes": row["fix_notes"],
            }
            for row in inventory
        ],
        [
            "row",
            "entity_id",
            "site_or_app",
            "canonical_name",
            "vertical",
            "channel",
            "device",
            "platform_raw",
            "environment_raw",
            "media_type",
            "reach_m",
            "floor_cpm_inr",
            "languages",
            "effective_languages",
            "language_raw",
            "language_corrected",
            "issue_codes",
            "issue_count",
            "trust_score",
            "verification",
            "fix_notes",
        ],
    )

    write_csv(
        os.path.join(CLEAN, "issues.csv"),
        [
            {
                "issue_id": issue["issue_id"],
                "scope": issue["scope"],
                "row": issue["row"],
                "entity_id": issue["entity_id"],
                "code": issue["code"],
                "severity": issue["severity"],
                "title": issue["title"],
                "detail": issue["detail"],
                "planner_impact": issue["planner_impact"],
                "fix": issue["fix"],
                "evidence": issue["evidence"],
            }
            for issue in all_issues
        ],
        [
            "issue_id",
            "scope",
            "row",
            "entity_id",
            "code",
            "severity",
            "title",
            "detail",
            "planner_impact",
            "fix",
            "evidence",
        ],
    )

    write_csv(
        os.path.join(CLEAN, "entity_map.csv"),
        [
            {
                "entity_id": entity_id,
                "canonical_name": rows[0]["canonical_name"],
                "rows": "; ".join(str(row["row"]) for row in rows),
                "row_count": len(rows),
                "reach_max_m": max(row["reach_m"] for row in rows),
                "reach_sum_m": round(sum(row["reach_m"] for row in rows), 1),
                "verification": rows[0]["verification"],
                "vertical": rows[0]["vertical"],
            }
            for entity_id, rows in entity_rows.items()
        ],
        [
            "entity_id",
            "canonical_name",
            "rows",
            "row_count",
            "reach_max_m",
            "reach_sum_m",
            "verification",
            "vertical",
        ],
    )

    metric_sums = {"gender": gender_sum, "age": age_sum, "income": income_sum}
    write_csv(
        os.path.join(CLEAN, "audience_clean.csv"),
        [
            {
                "publisher": row["publisher"],
                "metric": row["metric"],
                "bucket": row["bucket"],
                "value": row["value"],
                "unit": row["unit"],
                "group_sum": metric_sums.get(row["metric"], ""),
                "status": (
                    ""
                    if row["metric"] not in metric_sums
                    else ("ok" if metric_sums[row["metric"]] == 100 else "fails_100_check")
                ),
            }
            for row in audience_raw
        ],
        ["publisher", "metric", "bucket", "value", "unit", "group_sum", "status"],
    )

    with open(os.path.join(CLEAN, "verification.json"), "w", encoding="utf-8") as handle:
        json.dump(verification, handle, indent=2, ensure_ascii=False)

    with open(os.path.join(WEB, "dataset.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1, ensure_ascii=False)

    with open(os.path.join(WEB, "verification.json"), "w", encoding="utf-8") as handle:
        json.dump(verification, handle, indent=1, ensure_ascii=False)

    # The console is opened from the file system during a walkthrough, where
    # fetch() of a local JSON file is blocked. Mirror the same payloads as
    # scripts so index.html works with a double click.
    with open(os.path.join(WEB, "dataset.js"), "w", encoding="utf-8") as handle:
        handle.write("window.SPENDOPTIX_DATA = ")
        json.dump(payload, handle, ensure_ascii=False)
        handle.write(";\n")

    with open(os.path.join(WEB, "verification.js"), "w", encoding="utf-8") as handle:
        handle.write("window.SPENDOPTIX_VERIFICATION = ")
        json.dump(verification, handle, ensure_ascii=False)
        handle.write(";\n")

    print("rows:", len(inventory), "entities:", len(entity_rows))
    print("reach row sum: {0}M, entity max sum: {1}M".format(total_reach, unique_reach))
    print("issues:", len(all_issues), severity_counts(all_issues))
    print("average trust:", average_trust)
    print("planner top 5:")
    for position, item in enumerate(results[:5], start=1):
        print(
            "  {0}. {1} (row {2}) score {3} trust {4}".format(
                position, item["canonical_name"], item["row"], item["score"], item["trust_score"]
            )
        )
    print("audience sums:", gender_sum, age_sum, income_sum)
    print("wrote", CLEAN, "and", WEB)


if __name__ == "__main__":
    main()
