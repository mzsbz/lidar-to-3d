<!-- One sentence: what shipped. This is the first line of the land commit after squash. -->

Tracking issue: #

<!--
One paragraph: where this sits (arc and slice, if any), what it does, and every
deliberate behaviour change. Name any issues it folds in as referenced, not closed.
Reference issues descriptively only. Never write Closes / Fixes / Resolves before
an issue number: `change.mjs finish` closes the tracking issue after the merge and
posts this text on it as the closing report. The one exception is a pull request
for docs or comments only: it has no change, so write `Closes #NN` instead of the
`Tracking issue:` line.
-->

## What

<!-- One bullet per area, as built (not as proposed). Bold the area name; name the real symbols and files. -->

- **Area.**

### As-built notes for review

<!--
Delete this section if nothing applies. Otherwise one bullet each: where the build
departs from the design, judgment calls a reviewer should check, tests or fixtures
touched outside the change's own tasks, any break in test-first order.
-->

-

## Verification

<!--
MANDATORY. A task is done when a check proves it, not when the code looks right.
Open with the baseline: the base commit and its typecheck, lint and test counts.
Then one bullet per check: the exact command and what it showed (exit code,
counts, the key output line). Account for any change in test-file counts.
List test-first bite runs: which tests failed before the code moved, and how many.
-->

Baseline (`<base sha>`):

- `<command>`:

<!--
Evidence sections (optional): one `##` section per gate that produced more than a
pass/fail, such as a spec sweep's disposition tables or before/after screenshots.
Use a table whenever rows share columns.

## Why — only when the rationale is not evident from the paragraph above and ## What.
-->

## Remaining threads

<!-- MANDATORY. Where each loose end now lives (#NN), or: none -->
