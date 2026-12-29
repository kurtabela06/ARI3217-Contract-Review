# RD3 competency questions

Expected answers come from Section 5 of the supplied Task 29 notebook.
Observed answers will be recorded after querying the released graph.

## CQ1 — Which red flags should be read alongside another clause?

Expected reviewer-facing pairs:

- Anti-Assignment and Change Of Control, in both directions.
- Cap On Liability and Uncapped Liability, in both directions.
- Non-Compete, Exclusivity and No-Solicit Of Customers, each with
  Competitive Restriction Exception.

Expected total: seven results. The exception itself is the source of the
exceptionTo relationship. The reviewer query looks up that relationship in
reverse when starting from a red flag.

## CQ2 — Which clause categories refine License Grant?

Expected categories: Non-Transferable License, Affiliate License-Licensor,
Affiliate License-Licensee and Irrevocable Or Perpetual License.

## CQ3 — Which clauses sit upstream of the renewal notice period?

Expected order: Renewal Term, Expiration Date, Effective Date, Agreement Date.
Each step follows the dependsOn relationship from the previous category.
