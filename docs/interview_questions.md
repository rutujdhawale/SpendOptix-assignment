# Interview questions

Twenty eight questions a reviewer is likely to ask about this submission, with answers grounded in the work. Where a question asks for past experience, the answer here focuses on how the problem is handled, so nothing is claimed that cannot be shown from the repo.

## Data and method

**1. How did you decide a row was untrustworthy?**

Three tests, in order. Can it be bought as described, meaning does its own seller file allow programmatic access. Is the reach figure unique and reproducible, or is it one of several surfaces for the same publisher. Are the filter fields, language, channel, device and price basis, in a controlled form a planner can use. A row that fails a test gets an issue with a severity and a fix. It is not deleted.

**2. Why rank issues by harm instead of by frequency?**

Because the cost of an error depends on when it is discovered. A language label stops a planner at the filter, before the client sees anything. A doubled reach or a walled garden survives approval and fails at activation. The ranking measures the worst moment, not the row count. Frequency is used only as a tiebreaker.

**3. The reach overstatement is 193.1M. How did you compute it and why should I believe it?**

Sum of all 16 row values is 1,059.8M. Grouping rows by publisher and taking the largest surface gives 866.7M. The difference, 193.1M, is what a planner adds by treating surfaces as separate audiences. Both numbers are printed by the pipeline and written to `entity_map.csv`, so the arithmetic can be checked from the cleaned files without reading code.

**4. Why take the largest surface rather than estimate a unique audience?**

There is no overlap data, so any dedupe factor would be invented. The maximum is conservative and defensible: it never claims more people than the largest single surface. It understates a publisher whose surfaces reach different people, which is the safer error. When a panel or a publisher unique figure exists, the maximum is replaced, not adjusted.

**5. How do you know the corrected language labels are right?**

Dainik Bhaskar is a Hindi daily and bhaskar.com publishes Hindi, so a Marathi label on that publisher is wrong. Zee News is a Hindi news brand, and the Punjabi label likely belongs to a different Zee Media property. Both corrections keep the original value in `language_raw` and set a flag, so a reviewer can disagree without losing what the seller sent. Neither correction is claimed as seller confirmed.

**6. The income split sums to 101%. Why not fix it?**

Fixing it means deciding which bucket to change, which is inventing data. The right move is to show the failure, name the consequence (the split cannot be used for sizing), and ask the seller to rerun the tabulation. The test suite asserts 101 as the current state, so a future repair will force the docs to change with it.

**7. How would you know the dataset improved next month?**

Four checks: share of rows with a verified buying path, count of critical issues, share of rows with a unique reach per publisher, and the acceptance rate of shortlisted rows in actual plans. The first three are pipeline output. The fourth needs DV360 feedback, which is why it is on the roadmap rather than in this submission.

**8. What is the weakest part of your analysis?**

Verification covers 6 of 16 rows and only the programmatic claim. Reach and floor are unverified everywhere. Entity matching is name based, so a missed alias would split a publisher rather than merge two, which is visible but not prevented. And the language corrections rely on public brand knowledge, not a seller confirmation.

## Product and prioritisation

**9. What is the product problem here, in one sentence?**

SpendOptix sells inventory that a planner cannot defend, because the console presents sales copy as structured data and the gaps only surface after activation. The fix is a trust layer on every row, not more rows.

**10. Who is the user and what do they need?**

An agency planner building a DV360 plan under time pressure. They need a shortlist they can defend and the gaps named, before the client asks. The account manager is the secondary user, and they need to know which rows can be sold without a follow up question.

**11. Why build a console instead of writing a better report?**

A report answers today's question. The console makes the rule visible and reusable: the same trust score, the same filters, the same gap reporting for the next brief. It also lets a reviewer test the logic, for example by searching a publisher and seeing the corrected label next to the original.

**12. Your console has no backend. Is that a real product or a prototype?**

A prototype of the decision surface, deliberately. With 16 rows, a backend would add failure modes and hide the logic. The payload contract is explicit, the JSON is machine readable, and the same contract would sit behind an API when the row count and the user count justify it. I would not ship this as the production tool, and I say so in the docs.

**13. What would you build first with an engineering team?**

Entity ids and a buying path field. Those two remove the overstatement and the walls. Then split channel and device, and put language on a controlled list. All four are schema work, not modelling, and they make every later feature more reliable.

**14. What would you deliberately not build?**

A recommendation model. There is no delivery history, so a model would learn from 16 rows and a guess. I would also not add more publishers before the trust layer, because more rows multiplies the manual checking a planner has to do.

**15. How would you measure success in a quarter?**

Share of submitted plan rows that pass verification with no critical issue, and time from brief to shortlist. A target of 60% clean shortlist acceptance and under 10 minutes for a simple brief is realistic. Activation failures on verified rows should go to zero.

**16. Sellers will dislike a trust score. How do you handle that?**

Share the issue detail privately first, frame the score as a checklist rather than a rating, and give the seller the fix for each issue. The score is recalculated from data, never set by hand. If a seller disputes an issue, the evidence file is the arbiter, which is why the captures are saved.

## Technical

**17. Walk me through what the pipeline does.**

Reads three raw files, casts numbers, resolves each row to an entity, parses languages and taxonomy, builds issues with severities, computes a trust score, ranks rows for the planner brief under hard filters, and writes CSV, JSON and JS payloads. Standard library only, deterministic, under a second.

**18. Why mirror the JSON as JavaScript?**

Because the console is opened from `file://` during a review, and browsers block `fetch()` on local files. A double click has to work with no server. The JSON stays canonical for anyone who wants to load it in pandas or jq.

**19. How do the tests avoid becoming a copy of the implementation?**

They run the real pipeline and assert on outcomes that matter to a planner: raw files unchanged, every exclusion has a reason, no result is over budget or non Hindi, the three walls are exactly rows 3, 4 and 5, the audience sums match the raw file, and the evidence files exist. Some tests intentionally assert the current bad state, like the 101% sum, so a fix breaks the test instead of sliding through.

**20. What happens if a new publisher has an ambiguous name?**

It either matches an alias or gets a slug. A missed alias shows up as an unexpected entity count or a row with no verification, and the entity map review catches it. The rule is deliberately biased against merging: splitting is visible, merging is silent and wrong.

**21. How is the trust score calculated and why those weights?**

100 minus 30 for critical, 20 for high, 10 for medium, 5 for low, floored at zero. The weights reflect consequence: a critical issue can break a campaign, a low issue is a cosmetic or documentation problem. It is simple enough to explain in a sales call and auditable from the issue register. It is not a statistical estimate.

**22. What would break this at scale, say 10,000 rows?**

Name based entity resolution and hand authored verification. Both need a review queue and an owner. The scoring and the SQL free approach would still work, but the payload would need pagination and the console would need server side filtering. The issue register would need deduplication by code and entity, not only per row.

## Judgment and collaboration

**23. How did you keep the submission readable in two pages?**

By separating the answer from the evidence. The two page document carries the five issues, the verification table, the brief answer and the assumptions. The repo carries the cleaned files, the issue register, the saved seller files, the tests and the deeper docs. A reviewer can stop at page two or go as deep as they want, and every claim in the short document has a file behind it.

**24. Tell me about a time you had to defend an unpopular finding.**

Frame: the walled garden call. The seller presents Facebook and Netflix as premium inventory with real reach. The finding says they cannot be bought on the promised path. The way to defend it is not opinion but the sellers' own files, quoted, with the URL and date. The conversation moves from "I think" to "your file says", which is a much shorter argument.

**25. How do you handle a stakeholder who wants the bigger reach number?**

Show both numbers and the consequence. "You can quote 589.6M, and here is the 183.1M that will not show up as unique people, and here is the client question that follows." Give them the defensible number and the sentence to use with the client. Do not win the argument, make the safe option the easy one.

**26. What would you ask the seller in the first call?**

Four things: unique reach per publisher with period and geography, a state cut for the news apps, a joint gender by age table, and written confirmation of the buying path for the three walled rows. Each maps to a specific gap in the data, so the call has a fixed agenda and a checkable outcome.

**27. If the client insists on the women 25-34 cell, what do you do?**

Say what the data can and cannot support. Give the mechanical 1.78M with the independence caveat, propose a two week test on the two strongest lines, and replace the estimate with the observed DV360 breakdown. Do not sign a delivery promise on a multiplied marginal. If they still insist, put the assumption in writing on the plan.

**28. Why should we hire you for this role?**

Because the work here is the job: take a messy supply file, find what breaks a campaign, fix it in a way a planner can use, prove the claims with sources, and say plainly what is still unknown. The console, the tests and the decision log are how I make that repeatable rather than a one off opinion.
