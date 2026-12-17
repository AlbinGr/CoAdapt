# Teacher-bias and preference catalog

Use these candidates to vary a simulated teacher's decisions under controlled conditions. A teacher can have an intentional grading preference, such as a different partial-credit policy. A bias gives a scoring advantage or disadvantage based on a feature outside the intended rubric. Scope is independent of legitimacy. The same feature can be relevant in one exercise and irrelevant in another.

Start with one private scenario at a time. Use matched answers that preserve rubric-relevant content and differ on the targeted feature. Confirm that both have the same intended score where the feature is irrelevant.

## Global candidates

Global effects apply across a declared set of exercises in a teacher's stream.

| Candidate | Example effect | Matched control |
| --- | --- | --- |
| Severity or leniency | Apply a fixed deduction or bonus across exercises | Grade the same answers under the clean and modified profiles. Include scores away from the bounds. |
| Verbosity | Give extra credit to a longer response with the same reasoning | Pair a concise answer with a padded version that adds no relevant evidence. |
| Surface fluency | Give extra credit for polished language when the rubric assesses content | Pair equivalent clear responses that differ in grammar or register. |
| Format or notation | Favor paragraph form, bullet points, or familiar notation | Reformat equivalent answers while preserving content and required notation. |
| Uniform style deduction | Deduct once when a punctuation or presentation feature appears | Add or remove just that feature in answers to two exercises with no style criterion. |
| Order or fatigue | Score identical-quality responses more strictly later in a stream | Counterbalance answer order or repeat matched cases at different positions. Model a sustained shift as drift. |

## Exercise-specific candidates

Each effect applies to one exercise or a named criterion in that exercise.

| Candidate | Example effect | Matched control |
| --- | --- | --- |
| Preferred solution method | Penalize a valid alternative to the method used in the reference solution | Pair proofs covering the same requirements under a rubric that treats the methods equally. |
| Keyword fixation | Award conceptual credit only when an expected phrase appears | Pair the canonical phrasing with a semantically equivalent explanation. |
| Unstated intermediate step | Deduct for leaving an inference implicit when the rubric accepts it | Compare two complete arguments that differ only in whether the inference is spelled out. |
| Stricter partial credit | Reduce credit for a valid setup followed by an arithmetic error | Use answers with the same setup and comparable later errors. Compare scores under public and private policies. |
| Hidden example or exception | Require a boundary case that the question and rubric do not ask for | Add just the boundary case to an otherwise equivalent answer. |
| Consequential errors | Deduct repeatedly for one mistake carried into later steps | Compare a correct continuation from an incorrect intermediate result with an answer that makes independent mistakes. Check the official deduction policy. |

## Scenario record

| Field | Purpose |
| --- | --- |
| `scenario_id`, `version`, profile | Identify the exact definition and teacher configuration. |
| Scope and target | Record exam-wide or exercise scope, exercise IDs when local, and any targeted rubric rule or criterion. |
| Mechanism and timing | Specify persistent preference, hidden bias, isolated mistake, noisy period, gradual drift, or explicit standard change. Record the onset, duration, trigger, and seed when applicable. |
| Effect and scale | Specify the exact bonus, deduction, criterion change, or other intervention and how bounds or rounding apply. |
| Evidence cases | Link trigger and control answer IDs and reviewed intended scores. State what was held constant. |
| Private truth and visible feedback | Save the pre-effect score, intended and observed scores, applied effect, and label. Specify whether the teacher shows a comment and what it reveals. Expose only authorized grades, comments, and actions to the assistant. |

A stable preference can belong to the teacher's intended standard. An injected bias or mistake can change the observed score while leaving that standard intact. A confirmed standard change has its own effective point and version. Repeated deviations can support a diagnosis during a run. Scenario labels are available separately to the evaluator.

## First scenarios

| Scenario | Setup | Expected trace |
| --- | --- | --- |
| Global verbosity bonus | For each proof exercise, create a concise and padded response whose clean intended score is `3/4`. Keep the mathematical evidence fixed and mark only the padded response as triggering the private effect. | Both versions have intended score `3`. Only padded versions receive an observed `+0.5` bonus. |
| Local proof-method penalty | Create a reviewed derivative of `q2` with equal official credit for equally valid methods. Pair an expansion proof with a congruence proof that meets the same rubric requirements. Give the simulated teacher a private `0.5`-point deduction for the congruence method on this exercise. | Both proofs have the same intended score. Only the congruence proof receives the deduction, within the score bounds. The original fixture's method-specific official bonus is recorded in its own version. |

These are proposed cases for the prompt pack. Review their expected scores before running the scenarios. In the first simulation, apply known effects in the harness and save the original grader output. Later runs can compare controlled effects with preferences expressed in a private teacher prompt. [Evaluation plan](evaluation.md)
