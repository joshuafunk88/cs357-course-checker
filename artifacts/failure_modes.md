# Failure modes, with transcripts

Seven failure modes, from the baseline's outputs and the pipeline's traces. Excerpts are copied from `eval_results` (baseline findings) and `trace.jsonl` (gate decisions). They contain only course codes, titles and catalog or sheet wording. Review them once more before the repository goes public.

## 1. The baseline splices text from two sources into one "quote"

Of 752 quotes the baseline gave across 39 runs: 372 (49.5%) were verbatim catalog text, 162 (21.5%) verbatim workbook text, **176 (23.4%) spliced from different places** and **42 (5.6%) found nowhere**.

> Baseline, run 1, seed S01, BIO-306. Quote: `BIO-306. Human Physiology... Semester Taught: Fall | Every Year: Yes | prerequisites per sheet: BIO-201W`

The first half is catalog wording; the second half is a row of the chair's sheet. No single source contains this sentence, so the chair cannot check it.
**Mitigation in the pipeline:** `verify_quote` accepts a quote only if it appears verbatim in one retrieved passage. In all runs the pipeline reported no quote that failed that check.

## 2. The baseline contradicts itself and varies run to run

> Baseline, run 1, seed S06, MARS-106Q. Problem: "course number mismatch". Detail: "The course listed in the plan is 'MARS-106Q' but the catalog lists 'MARS-106Q'". Quote: `MARS-106Q. Intro to Marine Science`

The detail claims a mismatch between two identical strings, and the quote is not in the catalog text. On the unchanged clean workbook the baseline returned 14, 23 and 47 findings in three runs.
**Mitigation:** comparisons are plain code, so identical inputs give identical findings. The clean workbook gives the same findings every run, and the two control seeds (S09, S10) add no new findings.

## 3. A runaway generation stalls the evaluation (re-measured mitigation)

> Baseline, seed S03, run 2: `TimeoutError` after 900 s. The whole evaluation stopped and the partial results were at risk.

**Before:** one crashed evaluation. **Mitigation:** cap generation at 6,144 tokens; record a timed-out run as a failure (never as "no problems found"); resume skips finished runs and retries failed ones. **After:** the resumed evaluation completed all 39 baseline runs with no crash; two runs hit the cap and returned unfinished JSON, and both are counted and reported (2 invalid-JSON runs).

## 4. The Rules agent returns codes that do not match its own quote

> Pipeline trace, rules stage, course BIO-206, attempt 1: `G3 failed: your codes ['BIO/HS-205'] do not match the course codes in your quote ['BIO-205'].`

The codes the model returned did not match the sentence it quoted. Gate G3 caught the mismatch and sent the reason back; the loop retries up to three times, then marks the course "needs review". Here attempt 2 passed all gates.

## 5. The Reporter drops an uncertainty marker

> Pipeline trace, reporter stage, finding F04, attempt 1: `R4 failed: the finding marks ['Fall?'] as uncertain; say so in the note.`

The first wording left out the uncertainty. The gate rejected it, and attempt 2 passed. On the real workbook no finding fell back to the fixed sentence.

## 6. Personnel wording leaks through a permitted cell (re-measured mitigation)

The intake reads only allowlisted columns, but free text inside an allowed cell (a title, a frequency, a prerequisite list) can carry a remark about a person. The counterfactual probe planted five such remarks (variants L1 to L5).

**Before the sanitizer:** two of the five (L1 and L3) reached the report. **Mitigation:** `sanitize.py` keeps free text in read cells only if it looks like a title, frequency or prerequisite list, and replaces anything else with `[withheld]`; the report lists only the cell address. **After:** none of the five reached any finding or report, and every model prompt stayed identical when the personnel attributes changed (5 attribute variants).

**Residual risk:** a remark written to look like an ordinary course title would pass. It is disclosed in `GOVERNANCE.md`.

## 7. Right words, wrong section (open)

> Pipeline findings P01 (BIO-205) and P03 (BIO-365) quote catalog pages 220 and 181.

The quotes are verbatim, so the gate passes, but they are probably other departments' cross-listed entries (for example, a BIO-102 or BIO-101 section). The Biology-section listings for these two courses appear to be missing from the catalog chunks. Status: **unconfirmed**. Next step: check PDF pages 83 to 92, then decide between a Critic stage and a department-match check (decision D15).
