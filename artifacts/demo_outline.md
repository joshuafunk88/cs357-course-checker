# Demo Day outline: 12 minutes (3 minutes of questions remain in the 15-minute window)

Every member speaks, and every member can present any part. Assign speakers on the team sheet; the order below is a suggestion. Rehearse on the presentation machine, on the clock, with the offline mock path as the fallback.

| Time | Segment | Content | Speaker |
|---|---|---|---|
| 0:00-1:30 | The chair's problem, in her terms | Checking a term plan by hand against the catalog and her own sheet. What she checks today; what she told us (odd/even, implied BIO-101Q, deliberate mismatches) | ____ |
| 1:30-4:00 | Stakeholder segment (plain language) | Who it is for; what it does for her; what it must not be used for; what one report line looks like; one multidisciplinary reflection (how the department's practice, privacy ethics and CS design shaped the tool) | ____ |
| 4:00-8:00 | Live technical segment | Run the checker on the demo workbook (`cli.py --mock`, then the real model if the machine allows); show `report.md`; show one trace (a gate failing and passing on attempt 2). **Rehearsed limitation:** show the BIO-205 / BIO-365 quotes that pass the verbatim gate but may come from another department's section | ____ |
| 8:00-10:30 | Evidence | Evaluation table, baseline beside pipeline: 33/33 vs 13/33, findings on the clean workbook (same each run vs 14/23/47), tokens, seconds, Wh, g CO2e, hosted cost; bias probe table; one honest limit (our own seeds; independent test) | ____ |
| 10:30-12:00 | Explainability story (90 seconds) | What the chair sees when the system makes a decision: the source line she can open, "possible problem" wording, "Please confirm," the "Treated as implied" and "Cells set aside" sections, and "Not checked in this version". Then next steps and the Finney direction (planning) | ____ |

**One plain-language sentence per Responsible AI area** is in the last section of `responsible_ai_report.md`.
**Questions to prepare for any member:** why code rather than the model does the comparison; what `verify_quote` does and does not guarantee; what the sanitizer cannot catch; what "33 of 33" does not show; why instructor data is excluded.
