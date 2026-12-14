# Product strategy

## The product problem

SpendOptix does not have a data volume problem. It has a data confidence problem. A planner can already see 16 rows with reach, floor, format and language. What they cannot do is decide which rows to put in front of a client. The console presents sales copy as structured data, and the gaps only show up after activation.

The product goal for the next cycle is not "clean the dataset". It is "make every row defensible before it reaches a plan". That reframing changes the roadmap: the highest value work is not more publishers, it is a trust layer that travels with each row and a set of fields that make the row machine filterable.

## Who we serve

Primary user: agency planner, mid to senior, building a DV360 plan against a client brief. They are time poor, judged on plan quality and delivery, and they carry the blame when a line underdelivers. Their job to be done: "give me a shortlist I can defend, with the gaps named, in less time than it takes to build one myself".

Secondary user: SpendOptix account manager. They need to know which rows they can sell without a follow up question, and which ones will generate a support ticket.

Tertiary user: the data or engineering owner who maintains the feed. They need a register of defects with a fix per row, not a list of complaints.

## Product principles

1. A row is either buyable or labelled. There is no third state where it looks buyable but is not.
2. Missing beats invented. If state reach or a joint gender-age cell does not exist, the console says so. It never multiplies marginals and presents the result as a measurement.
3. One field, one meaning. Channel, device, price basis and buying path are separate fields, even if that makes the export wider.
4. Corrections are visible. A corrected language keeps the original value and carries a flag, so the buyer can audit the change.
5. The console explains its rank. A score without reasons trains planners to distrust the tool.

## North star and guardrails

North star: share of rows in a submitted plan that pass seller verification and have no critical issue. It captures both supply quality and planner behaviour, and it cannot be gamed by adding easy rows.

Supporting metrics:

- Time from brief to shortlist, target under 10 minutes for a simple brief.
- Share of shortlisted rows with a known buying path.
- Rows covered by a verified publisher seller file, currently 5 of 16, of which 3 were checked directly.
- Post activation discrepancy rate, meaning lines that deliver less than 80% of planned reach or fail to activate.
- Data request turnaround, meaning days from a planner question to a seller answer.

Guardrails:

- Do not increase row count while more than 20% of rows have a critical issue.
- Do not show an audience number without a coverage label.
- Do not rank a row above a verified row of similar fit unless the difference is explained.

## What to build, in order

### Now, the trust layer

1. Entity id on every row and a de-duplicated reach per publisher, with surface reach as a child. This alone removes the 193.1M overstatement.
2. A buying path and verification status per row, so walled gardens cannot be mistaken for open inventory.
3. Channel and device as separate controlled fields, with blended rows flagged.
4. Language as a controlled list with the original value kept and the correction flagged.
5. A visible issue count and trust score, filterable, so a planner can work only with clean rows.

### Next, the answer layer

6. State and top-city reach per row, or an explicit "national only" label.
7. Joint gender by age cells for the top rows, at least for the app inventory.
8. A buying brief that returns reasons, not just a rank: which constraints matched, which are unknown, which rows were hidden by a bad label.
9. A seller confirmation workflow, so a planner can request a floor or reach confirmation from the row and see the answer.

### Later, the learning layer

10. Delivery feedback from DV360 joined back to the row, so reach estimates can be calibrated.
11. A recommendation model that learns from accepted and rejected rows per planner, not a generic score.
12. Publisher facing scorecards, so supply quality improves at the source.

## Why this order

The first five items fix errors that invalidate a plan after it is sold. They are cheap, deterministic and independent of any new data partnership. Items 6 and 7 require publisher data and take longer, but they unlock the exact brief in this assignment. Items 8 to 12 are compounding investments that only make sense once the basics are trustworthy.

A different order, for example adding more publishers first, increases the number of rows a planner must manually check and makes the trust problem worse. That is the trap the current export is in.

## Prioritisation lens

For each candidate, score:

- Planner harm if wrong: activation failure and client-facing reach errors rank highest.
- Frequency of use: language, floor and device are touched on every brief.
- Cost to fix: entity resolution and taxonomy split are engineering light and data heavy.
- Defensibility: a fix that can be demonstrated with a public source or a seller confirmation outranks one that needs a new panel contract.

The five issues in the submission are the top of that ranking. Within them, reach double counting and walled gardens rank above language and taxonomy because they break the plan after approval, while a language error usually surfaces earlier.

## Packaging and rollout

Phase 1, internal: ship the cleaned export and the issue register to account managers. Use it to pre empt seller conversations. Success is fewer "why is this row wrong" tickets.

Phase 2, beta with three agencies: turn on the trust score and the planner brief in the console. Ask planners to flag any row they would not quote. Success is a shortlist acceptance rate above 60% and no activation failures on verified rows.

Phase 3, general: make verification status a filter default, require a buying path for every new row, and publish a monthly supply quality report.

## Risks and how to handle them

- Sellers resist a trust score. Mitigation: share the issue detail privately first, and frame the score as a checklist, not a rating.
- The score becomes a vanity metric. Mitigation: tie it to the issue register and recalculate from data, never manually.
- Partial audience data creates false confidence. Mitigation: coverage labels and explicit missing states.
- Entity resolution misses an alias. Mitigation: log unmatched labels and review them weekly.
- Planners ignore gaps and quote anyway. Mitigation: make the gap text part of the export and the client facing plan template.

## What success looks like in one quarter

A planner opens the console with a Hindi news mobile brief, sees five defensible rows, sees that Uttar Pradesh and women 25-34 are not measurable, and sends a seller request from the row. The client gets a plan with a named test and a named data dependency. Nobody discovers a broken line at activation.
