# Dataset summary

Counts are from the pinned local drafts and the bundled fixture, unless
marked as reported by a source. Student answer counts are response records,
not unique learners, and include blank submissions where noted. A reference
answer is a sample solution, not a rubric or a reading supplied with a prompt.
Imported human grades are stored separately in restricted references.

## Local datasets

| Dataset | Questions / prompts | Student answers | Reference answers available | Human grading available | Comment |
| --- | ---: | ---: | --- | --- | --- |
| [ASAG2024](asag2024/source.json) | 1,442 | 18,988 | Yes, all records | Yes, source-corpus grades | Seven short-answer corpora. Only 292 question groups have prompt text; the other 1,150 entries are placeholders, not distinct verified questions. Some prompts need missing images. Includes 39 blank responses and overlaps Mohler and DigiKlausur. |
| [DigiKlausur](digiklausur/source.json) | 17 | 646 | Yes, all 17 | Yes, 0–2 labels | German exam responses; 39 are blank. The separate grade matrix cannot be reliably joined to individual response rows. |
| [JorGPT English](jorgpt_en/source.json) | 50 | 3,041 | Yes, all 50 | Yes, teacher grades (0–10) and feedback | English translation of the Spanish release: same responses and 79 learners, not an independent sample. Includes 10 blank responses. |
| [JorGPT Spanish](jorgpt_es/source.json) | 50 | 3,041 | Yes, all 50 | Yes, teacher grades (0–10) and feedback | Original Spanish release. Includes 10 blank responses. Model and judge scores are separate from the teacher grades. |
| [Mohler open-ended](mohler/source.json) | 81 | 2,273 | Yes, all 81 | Yes, two rater scores and their average | English computer science short answers. Rater scores use 0–5 or 0–10 by exercise; the published average is always on 0–5. Derived from v2.0. |
| [Mohler v1.0](mohler_v1/source.json) | 21 | 630 | Yes, all 21 | Yes, two-rater average (0–5) | Original three-assignment release. Individual rater scores are not included. Substantially overlaps the open-ended import. |
| [Mohler v2.0](mohler_v2/source.json) | 87 | 2,442 | Yes, all 87 | Yes, two rater scores and their average | Original full release. Includes 81 open-ended items and six items excluded from the authors’ published research subset. |
| [HiTZ SciArgEU](sciarg_eu/source.json) | 9 | 1,463 | No; rubrics only | Yes, instructor labels and 45 comments | Original Basque reasoning responses. Two questions (377 responses) require diagrams. No verified learner-level split or English translation. |
| [ASAP 2.0](asap_2/source.json) | 7 | 24,728 | No; rubric and source readings | Yes, holistic scores (1–6) | Source-based persuasive essays: 17,307 train and 7,421 test. Counts are from the pinned files, not the upstream README. Shares 12,873 essay IDs with official PERSUADE. |
| [Official PERSUADE 2.0](persuade_2/source.json) | 15 | 25,995 | No; rubrics only | Yes, holistic scores (1–6); discourse annotations in the source | Argumentative essays. Repeated discourse rows are grouped by essay within each split. Two text variants of one shared train/test ID are retained without a benchmark split. |
| [Synthetic proofs](synthetic_proofs/source.json) | 2 | 0 (5 synthetic) | Yes, both | No | Bundled development fixture with authored proof responses, reference solutions, and rubric rules. |

## Sources not imported

| Dataset | Questions / prompts | Student answers | Reference answers available | Human grading available | Comment |
| --- | ---: | ---: | --- | --- | --- |
| [EngSAF](README.md#engsaf-engsaf) | 119 (reported upstream) | ~5,800 (reported upstream); 5,579 in the pinned mirror format | Yes, in the documented format | Yes, human-derived ordinal labels (0–2) | English engineering responses. Access requires author authorization; the mirror’s LLM-generated rationales are not human feedback. |
| [Luxembourg medical short answers](.ressources/dataset-audit.md#luxembourg-medical-short-answer-grading) | 82 (study) | 2,288 (study) | Sample solutions or rubrics reported; exact coverage unverified | Yes, numeric grades reported | Request-only medical dataset; no pinned export. |
| [AP Central past exams](README.md#ap-central-past-exams) | Varies by course and year | Varies by course and year | Scoring guides; no verified reference-answer collection | Yes, scored student samples | Materials are separate PDFs, not a linked corpus. Requires reuse review and manual curation. |
| [PERSUADE Kaggle mirror](.ressources/dataset-audit.md#new-candidates) | Unverified | Unverified | Unverified | Unverified | The mirror payload was not verified. The official PERSUADE 2.0 release is listed above instead. |

See the [dataset guide](README.md) for download and reading instructions and
the [audit](.ressources/dataset-audit.md) for access and overlap details.


EngSAF citation: Aggarwal, Dishank, et al. "“I Understand Why I Got This Grade”: Automatic Short Answer Grading (ASAG) with Feedback." International Conference on Artificial Intelligence in Education. Cham: Springer Nature Switzerland, 2025.