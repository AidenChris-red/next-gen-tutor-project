# 3.1 precommit

Before engine changes, reserve KICE mock sittings dated 2017-09-07, 2017-06-02 and 2016-09-01 (board 1500236), both tracks, all 22–30 inclusive. Six papers, 54 short answers, no replacement. Previous 54 and 36 are regression/development only. Compare dbd8f7b with frozen 3.1 using default PDF reading. No hand corrections. Freeze predictions and input digests in Git before fetching official keys. Score one exact integer per label, multiple or missing responses held. Report totals, unique numbered stem coverage, structured operation coverage, attempts, correct, wrong, held over all, conditional precision among attempts, wrong among checked. Triage by first observable blocker. No keys or source text in Git.

Reading quality separately on all nine checks.korean_reading controls using unchanged exact scoring. No audited expression ground truth on the KICE papers. Also report authored transformations separately, including rewording, numeric change, constraint change and contradictions. Review first-error detection separately on original written traces. Never pool these with official results.

Before inspecting any reserved stems, define the structural metric as a unique numbered stem with a non-held typed operation. It is a coverage proxy, not evidence that the operation is semantically correct. Report a separate manual reading audit on 22 and 23 of each reserved paper (12 total). Compare every mathematical group, including signs, grouping, indices, vectors, and bounds with the rendered original. Ignore spacing only and allow equivalent explicit layout notation. Count a missing or ambiguous stem as a failure. Compare both versions after prediction freeze.

## Follow-up after flat first holdout

The first 54 yielded 9/54 on both builds. Move them to regression. Before changing the engine further reserve 2017, 2018 and 2019학년도 CSAT, odd forms, both tracks, 22–30 inclusive (54). Board 1500234, posted 2016-11-19, 2017-11-24, 2018-11-16. Same metrics and visual audit, no manual edits. Compare dbd8f7b, 3e74761 and final build. Paper archives only until prediction freeze. Report both holdouts even if performance declines.
