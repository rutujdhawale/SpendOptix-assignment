# Problem understanding

## The brief

SpendOptix sells premium Indian OTT, CTV and regional web inventory as curated deals that planners activate in DV360. The take-home gives a 16-row export from the planner console and asks for four things:

1. The top five data issues, ranked by how much they hurt planner trust and campaign delivery, plus a cleaned version of the file with assumptions written down.
2. Verification of any three rows against public sources.
3. A half-page PM answer to one brief: Hindi news, mobile, Uttar Pradesh, women 25-34, floor under INR 100.
4. Optional: a dedupe or crawler script.

The time box is about four hours, and the submission is built to be reviewed in five minutes and audited in thirty.

## Who the planner is

A media planner at an agency, building a plan for a client in DV360. They have a budget, a target audience, a geography and a CPM ceiling. They use the SpendOptix console to answer three questions in order:

1. Is there inventory that fits this brief?
2. Can I trust the numbers I am about to put in the deck?
3. If the client says yes, can this actually be activated?

The current export answers question 1 reasonably and fails 2 and 3. Most of the trust damage comes from the same root cause: the file stores marketing descriptions where it should store dimensions.

## What "trustworthy" means here

Not "accurate". No planner expects a publisher's reach to be audited to the person. They expect:

- A number means one thing. Reach has a period and a definition. Floor has a currency and an auction type.
- A row is buyable by the path the console implies. If it cannot be bought in DV360, it does not sit in the same list as rows that can.
- Filters do not lie. A Hindi filter returns Hindi inventory. A mobile filter returns mobile inventory.
- Duplicates are linked. Two rows of one publisher do not add up to new people.
- Gaps are visible. If state or joint gender-age data is missing, the console says so instead of producing a confident rank.

Trust is therefore a property of the row, not a feeling about the vendor. That is why the cleaned file carries a trust score and an issue register per row.

## What the user is actually trying to do

The brief in part 3 is not a data question, it is a planning question with a data gap. The planner needs to decide whether to recommend SpendOptix inventory to a client, how much to commit, and what to promise. The honest answer is not a precise reach number for UP women 25-34. It is a shortlist that can be defended, a small test, and a list of data the seller must provide before a larger buy.

This reframing drives the whole submission: the deliverable is a decision aid, not a cleaned spreadsheet with nicer formatting.

## Scope

In scope:

- All 16 rows in the brief, preserved exactly.
- The tv9hindi.com audience split that accompanies the rows.
- Public authorized seller files for verification.
- A static console that a non-technical reviewer can open and use.
- A cleaned file and issue register that a data team could adopt.

Out of scope, and deliberately so:

- Buying or scraping additional audience panels. No paid data, no panel access.
- Guessing state reach or joint gender-age cells. They are marked missing.
- Rebuilding the DV360 integration. The submission describes the contract, not the connector.
- A database or backend. The dataset is 16 rows; a server would hide the logic rather than prove it.

## Success criteria

- A reviewer can run two commands and reproduce every number in the submission.
- Every claimed issue points to a specific row or field, not a general complaint.
- Three rows are verified with a source, a status code and a quoted or listed seller set.
- The half-page answer distinguishes what the data supports from what it does not, and still gives a recommendation.
- The console works offline, from a double click, on a laptop with no Python running.

## Assumptions and open questions

Assumptions used throughout:

- `floor_cpm_inr` is a gross INR CPM. The name says CPM and INR; gross versus net is an assumption because the file does not say.
- `reach_m` is people, not households or impressions.
- Marathi on bhaskar.com and Punjabi on Zee News are label errors, not separate regional editions, because the row names and formats match the Hindi properties.

Questions I would ask the seller before quoting anything:

- Is the floor gross or net, and is it open auction, PMP or preferred deal?
- What period, geography and uniqueness rule does each reach figure use?
- Can you provide state-level delivery and joint gender by age for the app rows?
- Which surface does each row actually sell, app or web, and is the mobile share of Web/mWeb separated?

## What the reviewer should take away

The submission is not "the data has errors". It is "here is the smallest set of changes that makes the console safe to plan on, ranked by what breaks a campaign first, with the proof for each claim and a working prototype of the fixed view".
