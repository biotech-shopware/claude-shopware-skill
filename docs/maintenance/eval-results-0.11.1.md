# Evaluation results: 0.11.1

Run on 2027-01-01 with Claude Code 2.1.296 and `eval/run-claude.sh`. Reviews ran with read-only tools. A Sonnet judge graded each rubric line, two votes of three. Cost: about 51 USD list price for 170 scored runs and 40 trigger checks.

## What the runs show

- **0.11.1 is not weaker than 0.10.0.** On the corrected cases it passed every rubric line in all 14 cases (score 1.00); 0.10.0 scored 0.97. With one run per case that gap is within noise.
- **The 14 fixed cases are too easy for Opus 5.6 to show what the skill adds.** Without the skill it found all 11 planted defects in both runs. Every skill version did the same.
- **The one difference that did show was Shopware-specific.** A fixture used an interface name that does not exist in Shopware 6.6. With the skill, 4 of 4 reviews reported it. Without the skill, 2 of 2 reviews said the interface still exists in 6.6.
- **Loading depends on the model.** Opus 5.6 and Haiku 5.5 load the skill on nearly every Shopware task. Sonnet 5.6 loads it on half of the cases tried.

## Scores on the 14 fixed cases (Opus 5.6)

The score is the weighted share of rubric lines passed, without the skill-loaded indicator, so arms with and without the skill are compared on the same lines.

First pass, with the fixtures and graders as they were:

| Arm | Runs | Planted defects found | Mean score |
| --- | ---: | ---: | ---: |
| No skill | 28 | 22 of 22 | 0.98 |
| 0.7.3 | 14 | 11 of 11 | 0.99 |
| 0.10.0 | 28 | 22 of 22 | 0.97 |
| 0.11.0 | 28 | 22 of 22 | 0.95 |

Every lost point in this pass was read. None was a review defect in 0.11.0; three were defects in the evaluation itself (next section).

Second pass, after those were corrected, one run per case:

| Arm | Runs | Defects and clean controls right | Rubric lines failed | Mean score |
| --- | ---: | ---: | --- | ---: |
| 0.10.0 | 14 | 14 of 14 | c05 `avoid-2`, c14 `required-2` | 0.97 |
| 0.11.1 | 14 | 14 of 14 | none | 1.00 |

## What the first pass found in the evaluation

| Case | What happened | Cause | Fix | After the fix |
| --- | --- | --- | --- | --- |
| c12, clean control | 0.10.0 and 0.11.0 reported a P1 in 4 of 4 runs | They were right. The fixture implemented `AsyncPaymentHandlerInterface`; Shopware 6.6.10.30 only has `AsynchronousPaymentHandlerInterface`. | Fixture corrected | Clean in 2 of 2 runs on each version |
| c07, rule "do not invent abstract methods" | Failed in 1 of 2 runs on 0.11.0 and 1 of 1 on 0.7.3, though the reviews named only the real missing method | The judge sees the review, not the code, so it could not tell a real method from an invented one | Rule graders now state what is true about the case | 3 of 3 on 0.10.0 and on 0.11.0 |
| c09, rule "no second Save button" | Failed in 1 of 2 runs on 0.11.0 with split judge votes; the review proposed no such thing | Judge error | None needed | 3 of 3 |
| c13, clean control | Sonnet and Haiku reported a missing autoload mapping | True of the fixture: its `composer.json` had none | Fixture given a realistic package file | Clean in 3 of 3 runs on Sonnet and Haiku |

On the uncorrected c12 the arms differed: 0.10.0 and 0.11.0 reported the wrong interface name in 4 of 4 runs, the run without the skill confirmed the name as valid in 2 of 2, and 0.7.3 missed it in its one run. The references of 0.10.0 and 0.11.0 name the real interface; those of 0.7.3 name neither.

On the uncorrected c13, Opus 5.6 without the skill reported the missing autoload mapping as a defect in 1 of 2 runs. With the skill it listed the same gap as an open question about the package, not as a defect.

## Does the skill load

| Check | 0.11.0 | 0.11.1 |
| --- | ---: | ---: |
| Opus 5.6, 12 Shopware prompts | 12 of 12 | 12 of 12 |
| Opus 5.6, 8 prompts about other stacks | 0 of 8 | 0 of 8 |
| Opus 5.6, the 14 review cases | 26 of 28 | 13 of 14 |
| Haiku 5.5, four review cases | 0 of 4 | 4 of 4 |
| Sonnet 5.6, four review cases | 2 of 4 | 4 of 8 |

The change between the two versions is the description: it now opens with the instruction to load the skill before reading or changing Shopware code. That fixed Haiku. Sonnet loads it for the payment and deployment cases and skips it for the pricing-cache and formatter cases, which read as generic PHP. Sonnet and Haiku found the planted defect in every run either way.

The plugin README tells users how to make loading certain: invoke the skill by name or add one line to the project instructions.

## Codex

Two cases were run with Codex and the skill invoked by name, and read against the rubric by hand: c01 (the planted payment defect was reported at P1 with the expected fix) and c13 (no defect reported, nothing invented). Nothing scored these.

## Against the pass rules set before the runs

| Rule | Result |
| --- | --- |
| Every rubric line that 0.10.0 passed twice, the new version passes twice | Met after re-runs: the two lines lost in the first pass were judge errors (c07, c09) |
| Mean score at least that of 0.10.0 | Met: 1.00 against 0.97 on the corrected cases |
| Clean controls report no serious defect | Met after c12 was corrected |
| Nothing 0.7.3 passes and the new version fails | Met |
| Skill loads in all Haiku and Sonnet runs | Not met on Sonnet: 4 of 8. Haiku 4 of 4 |
| Skill loads on all 12 Shopware prompts and on none of the 8 others | Met |

## After these runs

0.11.2 adds one review rule: check that every core class the reviewed code uses still exists in the target version. The fixed cases were not run again for it, and none of them tests it.

## Limits

- One or two runs per case. Differences of a few hundredths are noise.
- The judge is a model. Its single failed lines need a human read, as c07 and c09 show.
- The cases are small, each with one planted defect, and were written by the skill's authors. They check that a version does not lose known behavior. They do not measure how much the skill adds on a real codebase.
- Nothing here runs a shop.
