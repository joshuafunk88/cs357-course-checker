# Independent seeded-error test (Micah's hidden-error workbook)

Status: full-pipeline result recorded Dec 9, 2026 (model qwen3:14b, digest bdbd181c33f2). Micah's own list of planted errors has not been compared with this table yet; the "planted change" column was recovered by diffing his workbook against the original, so confirm each row with him.

Protocol: the checker's deterministic layer (`run_checks`) was run on his workbook before the workbook was compared with the original, and nothing in the checker was changed afterwards. Josh then ran the full pipeline locally on the same workbook: run-20261209-183844, 22 findings, 65 model calls, 17,899 prompt + 2,436 completion tokens, 0 reporter fallbacks, 0 invalid findings.

| # | Planted change (from the diff) | Full pipeline result | Counts as |
|---|---|---|---|
| 1 | BIO-429W: catalog term changed from Spring to Fall (plan has it in Spring 2027) | Finding F05: term mismatch for BIO/BCMB-429W | **Found** |
| 2 | BIO-419W: typical cap changed from 16 to 0 | Nothing about the cap (F04 on BIO-419W is the existing "Fall?" term question) | Not found |
| 3 | BIO-435W: instructor initials changed (CF to CB) | Nothing (instructors are not a checked field) | Not found |
| 4 | BIO-449W: course number changed to 601W | Finding P04: "no prerequisite rule for BIO-601W was found in the catalog text". Names the course but does not say the number is wrong | Pointed at, not diagnosed |
| 5 | New catalog row "267 Bio-systems": no department prefix, frequency "Np", prerequisite "Bio-210W" | "Cells set aside" section lists catalog AY26-27!F52 and J52 for the chair to check by hand | Pointed at, not diagnosed |

Blind scoring: **1 of 5 found outright; 3 of 5 where the report points at the right place (2 of those only indirectly); 2 of 5 missed.** No false findings were added by the changes.

What this shows: the checker is reliable on what it checks (plan versus the chair's term sheet) and mostly blind to bad values inside the catalog sheet itself. The "Cells set aside" fallback and the no-rule-found prerequisite note surfaced two of the three catalog-sheet edits, but only indirectly. Candidate fixes (not yet built): flag a typical cap of 0 or blank; flag a frequency value outside Yes / No / No (odd) / No (even); flag a catalog number with no department prefix or outside the catalog range. If they are built, report the new score separately and state that Micah's workbook is then no longer a blind test.

Also seen in this run (for the failure-mode write-up): P01 quotes catalog page 220, which is a different course's prerequisite text (BIO-205L), to support a claim about BIO-102Q. That is the known wrong-section quote problem (failure mode 7), so it is still open in the current build.

## After the test: three catalog-sheet checks added (Dec 9, 2026)

The test exposed that the checker did not look at values inside the chair's catalog sheet itself. We added three deterministic checks: typical capacity of zero or less (`catalog_cap_zero`), an "Every Year" value that is not Yes / No / No (odd) / No (even) or a question-marked version (`catalog_frequency_unrecognized`), and a course number outside 100-499 (`catalog_number_out_of_range`). Messages carry only the row and course number, never the cell text. Tests: 4 new (26 total).

Re-run on Micah's workbook after the fix: the three checks fire on rows 38 (419W, capacity 0), 48 (601W) and 52 ("267", frequency "Np"); the original workbook still gives its 17 findings, so no new false alarms there. **This re-run is not a blind test:** the checks were written after seeing what the test exposed. Report it as "1 of 5 found outright on the blind run; 4 of 5 after adding checks for the gaps it showed". The instructor change (BIO-435W) is still not detected by design: who teaches a course is not a checked field.
