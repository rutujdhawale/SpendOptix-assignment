# Product decisions

A decision log for the submission. Each entry states the choice, the alternatives and the tradeoff, so a reviewer can disagree with the reasoning rather than guess at it.

## D1. Rank issues by campaign harm, not by how often they appear

Options: count how many rows each defect touches, or estimate what happens to a plan when the defect is used.

Choice: harm first. Reach double counting and walled gardens rank above language and taxonomy, even though language touches more rows than walled gardens.

Why: a language error usually stops a planner at the filter stage, where it is cheap to fix. A walled garden or a doubled reach survives approval and fails at activation, when the client has already seen the plan. Frequency is a tiebreaker, not the ranking.

Tradeoff: the ranking is a judgement, not a formula. A reviewer can argue that the 101% income sum is worse than a taxonomy split. The issue register keeps both visible so the argument is about priority, not about whether a problem exists.

## D2. Deduplicate reach by publisher maximum, not by inventing a unique audience

Options: leave the sum and add a warning, build a probabilistic dedupe from panel overlap, or take the largest surface per publisher as a conservative entity reach.

Choice: entity maximum, with surface reach kept as a child figure and the sum shown as the overstated number.

Why: the file has no overlap data, so a probabilistic dedupe would be fabricated precision. The maximum is defensible to a client: it never claims more people than the single largest surface shows. It also makes the 193.1M gap visible, which is the real finding.

Tradeoff: the maximum understates a publisher whose surfaces genuinely reach different people. That is acceptable for a trust fix, because understating is safer than overstating and the surface numbers are still available.

## D3. Exclude contradicted rows from planner results, keep them in inventory

Options: remove the rows entirely, keep them and add a warning badge, or keep them visible but out of the ranked shortlist.

Choice: keep them in the inventory with a contradicted badge and a critical issue, but exclude them from planner results. They appear in the excluded list with a reason.

Why: deleting a row hides the fact that the seller offered it. A reviewer needs to see that Facebook, WhatsApp and Netflix were in the file and why they fail. Excluding them from the shortlist prevents a planner from ranking reach they cannot buy.

Tradeoff: the console has two places to look, inventory and results. The badge and the fixed filter make the split predictable.

## D4. Correct the two language labels but keep the original value

Options: overwrite the wrong label, leave the label and add a note, or correct in a separate field with a flag.

Choice: a separate `effective_languages` field with `language_raw` preserved and `language_corrected` true. The two rows are also listed under "hidden by bad labels".

Why: a planner needs the row in a Hindi filter, so leaving the wrong label makes the tool useless. But an audit needs to see what was sold, so overwriting is not acceptable. The pair of fields gives both, and the hidden callout proves the filter failure rather than hiding it.

Tradeoff: the export has more columns and a derived field that someone could misuse. The docs and the console both state that the effective field is for matching only.

## D5. Make floor a hard filter, not just a score component

Options: rank all Hindi rows and give more points for a low floor, or filter to under INR 100 and score the survivors.

Choice: filter first. Floor is part of the brief, not a preference. It is still scored inside the explanation so the CPM fit is visible.

Why: a "best match" that costs INR 218 against a sub INR 100 brief is not the best match, it is a different brief. Ranking it fifth with a gap line invites a planner to quote it anyway.

Tradeoff: the shortlist is smaller and the console has fewer rows to show. That is the honest answer. The excluded list still names the over budget rows so the planner can see what they are giving up.

## D6. Use a simple, explicit trust score

Options: a weighted model with field level weights and recency, a machine learned score, or a transparent deduction from severity.

Choice: 100 minus fixed severity weights, floored at 0.

Why: with 16 rows and no historical outcome data, any learned model would be overfit. A fixed deduction is explainable in a sales call and auditable from the issue register. A planner can see exactly why row 13 scores 35.

Tradeoff: the score double counts a row with two similar issues, and it treats every critical issue as equally bad. Both are acceptable at this scale. The model becomes a learning problem only after there is delivery data, which is item 10 in the roadmap.

## D7. Treat dataset issues separately from row scores

Options: let a dataset issue reduce every row's trust, or report it once at the dataset level.

Choice: dataset issues appear in the register and the KPI panel but do not reduce individual row scores.

Why: a row is not less buyable because the schema lacks a currency field. Penalising all rows equally would flatten the score and destroy its ability to separate good rows from bad ones.

Tradeoff: the average trust of 68.4 does not include schema problems, so it can look better than the overall data quality. The KPI panel and the findings correct that impression.

## D8. Ship a static console instead of a notebook or a dashboard server

Options: a Jupyter notebook, a Streamlit app, or a static HTML console.

Choice: static HTML, CSS and JS, with data mirrored as JS for `file://`.

Why: the reviewer must be able to open the submission from a link or a folder with no setup. A notebook requires Python and hides the interface behind code. A server can fail on a locked down laptop. The static console also forces the data contract to be explicit.

Tradeoff: no live queries and no persistence. For 16 rows, neither is needed. The JSON payload is still there for anyone who wants to analyse it in pandas.

## D9. Verify six rows, not the minimum three

Options: verify exactly three rows as asked, or verify three positives and also test the cheapest claims to falsify.

Choice: six. Three positive checks prove the method works. Three negative checks show that the same method catches bad rows, including two walls that a surface level review would miss.

Why: a submission that only confirms what the seller says is less convincing than one that finds a contradiction. The Facebook and Netflix files are short and decisive, and WhatsApp has no file at all.

Tradeoff: more work inside the time box, and a longer verification section. The evidence files are small text captures, so the cost is low.

## D10. Keep the raw files immutable and derive everything

Options: fix the CSV in place, or keep raw and write cleaned outputs.

Choice: raw is read only, cleaned files are generated, and the pipeline can be rerun at any time.

Why: the reviewer can compare what was received with what was produced. Every correction is reviewable as a rule, not as a silent edit. It also makes the tests meaningful, because they run the same rules over the same inputs.

Tradeoff: two copies of the data and a generation step. For a data trust assignment, the audit trail is worth more than the convenience.

## D11. Show missing constraints, not a single confidence number

Options: return a top recommendation with a confidence score, or return a ranked list with explicit gaps and a coverage panel.

Choice: ranked list with score bars, gap bullets, and a coverage grid that marks Uttar Pradesh and women 25-34 as missing.

Why: the most important finding in this brief is not which row wins, it is that two of the five constraints cannot be measured. A confidence score would hide that. A gap list makes the planner ask the right question before the client does.

Tradeoff: the interface is busier and the answer is less decisive. The recommendation still exists, in the submission and in the first three results, so decisiveness is not lost, it is qualified.

## D12. Report the 101% income sum instead of repairing it

Options: normalise the buckets to 100, drop the income split, or show it with a failure flag.

Choice: keep the values, compute the sum, mark the group as failing, and explain the consequence.

Why: repairing it would require choosing which bucket to change, which is inventing data. Dropping it would hide a quality signal. Showing the failure is the honest middle and it demonstrates the check the seller should automate.

Tradeoff: the audience tab shows a visibly broken chart. That is the point. A reviewer should see that the submission checks its own inputs rather than trusting them.

## D13. Write the submission in markdown, with a separate two page document

Options: a slide deck, a long report, or a short document plus a repo.

Choice: `SUBMISSION.md` is the two page answer, the repo holds the evidence, and the docs hold the depth.

Why: the brief asks for a short document and a cleaned file. A deck would hide the working and a long report would not be read. The split lets a reviewer read the answer in five minutes and go as deep as they want.

Tradeoff: markdown is less polished than a designed PDF. It is also easier to verify, diff and regenerate, and the reviewer can read it in any editor.

## D14. Label the women 25-34 number as an illustration

Options: omit the number, present it as an estimate, or present it with a clear independence caveat.

Choice: present 1.78M, label it mechanical and explain the independence assumption in the console, the docs and the submission.

Why: the client will ask "so how many women 25-34 are there". Saying "we cannot know" without any number feels evasive. Giving the arithmetic with an explicit caveat shows both the ceiling of the data and the discipline not to oversell it.

Tradeoff: a careless reader could quote 1.78M without the caveat. The caveat is repeated in three places to make that hard.
