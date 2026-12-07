# Literature Review: Case-Validated Instruction Learning from a Fallible, Changing Expert

**Implementation mapping.** This review informs the research controls and claims, not the order of the first build. [MY_STRUCTURE.md](MY_STRUCTURE.md) specifies a synthetic exam with two simple prompted graders and scripted teacher dialogue. [PLAN.md](PLAN.md#12-implementation-sequence-and-completion-gates) adds an early local workbench for reviewing input drafts, then stages the ideal-feature condition, exact-reference simulator, and full replay as scientific extensions. The literature findings below are unchanged.

## Executive synthesis

The proposed project studies a genuinely important and still incompletely solved problem: **how an AI can learn one particular expert’s subjective, evolving judgment standard from sequential interaction without treating every observed correction as equally trustworthy**. Its intended contribution is not “personalized grading” alone, nor ordinary human-in-the-loop rubric refinement, but a specific separation problem among four latent causes of disagreement: the AI made an error; the human made an isolated error; the human applies a stable but previously hidden criterion or scoped exception; or the human’s standard itself has changed. The proposed state \(S_t=(I_t,D_t,H_t)\), precedent checks, rule versioning, replay of validated cases after edits, and explicit teacher adjudication are therefore best understood as a **continual, interpretable preference-inference system with human-confirmed causal diagnosis of feedback** rather than as another automated grading method. That framing is faithful to the proposal. fileciteturn0file0

The strongest adjacent literatures are now substantially closer to the proposal than they were even two years ago. Personalized reward models can adapt to individual users with little feedback; 2026 work includes meta-reward models, Bayesian cold-start questioning, online dueling-bandit personalization, personalized generative reward models, and benchmarks designed specifically to distinguish personal preferences from generic response quality. citeturn228693search3turn228693search2turn228693search1turn754719search2turn754719academia9 Reliability-aware preference optimization and disagreement-aware modeling also explicitly separate unreliable supervision from genuine heterogeneity. citeturn931594search5turn931594search4turn819669search4 These works materially narrow the novelty claim: **“learning an individual preference online from sparse feedback” is no longer novel by itself**.

What still appears distinctive, based on the literature surveyed through 13 November 2026, is the *combination* of (i) a single authoritative but fallible supervisor, (ii) a nonstationary latent standard, (iii) human-readable rules as the primary learned object, (iv) precedent-based contradiction tests before accepting corrections, (v) explicit separation of error, exception, hidden criterion, and genuine standard change, (vi) versioned rules and cases with replay after edits, and (vii) evaluation against a simulated *intended* standard rather than merely observed labels. I did not find a published method that implements this full loop. That is a defensible but carefully bounded novelty statement, not evidence that individual components are new. citeturn738535search7turn457261academia12turn931594search5turn790076search3turn450384search8

There is, however, a fundamental theoretical caveat that should move much closer to the center of the funding argument. Under sufficiently general instance-dependent noise, **one annotator’s observed labels are not enough to identify which labels are errors and which reflect the latent target**; Nguyen, Ibrahim, and Fu prove an analogous non-identifiability result for single-annotator instance-dependent outliers. Likewise, recent preference-learning theory shows that latent utilities are not generally identifiable from arbitrarily limited binary comparisons without structural assumptions. citeturn819669search3turn303033search1turn303033academia45 Thus C2 cannot be a universally solvable classification problem. The project becomes intellectually stronger if it states that it will characterize the **conditions under which the causes become distinguishable**—through precedent equivalence, monotonicity/dominance assumptions, persistent behavior, explicit comments, controlled queries, or structural priors—and quantify the unavoidable contamination/adaptation-delay frontier.

That reframing leads to a useful formal decomposition. Let the intended standard be a time-varying latent utility or grading functional

\[
P_t(x)=h\!\left(u_t(z(x))\right),
\]

where \(z(x)\) is a criterion profile, \(u_t\) maps that profile to latent value, and \(h\) maps value to an ordinal grade. The observed teacher grade is

\[
Y_t \sim Q_t\!\left(\,\cdot\mid P_t(x_t),x_t,c_t\right),
\]

where \(Q_t\) captures isolated mistakes, systematic biases, fatigue/order effects, and other observation noise. The project attempts to infer both \(P_t\) and the state of \(Q_t\) from one sequential rater while using human queries to break ambiguities. Classical reward learning tends to conflate \(P\) and \(Q\); classical noisy-label models usually hold \(P\) fixed; drift methods detect a change in \(P\) or \(Q\) but do not determine its normative meaning; educational rater models often estimate rater severity/drift offline rather than interactively. citeturn457261academia14turn819669search1turn790076search1turn496477search8 That intersection is the proposal’s strongest conceptual niche.

The project’s second strong idea is that **criterion profiles, equivalence, and Pareto dominance supply structural information before statistical sample sizes become large enough for residual-based drift detection**. This is well aligned with multidimensional rubric work, monotone preference learning, and partial-order reasoning. Yet it should be presented as a testable structural prior rather than a universal law: two responses can have equal extracted criterion profiles yet legitimately differ because the profile omitted a hidden dimension, while Pareto dominance only constrains grades if all relevant dimensions are represented and genuinely monotone. citeturn450384search8turn450384search0turn450384search1

For the 500-hour feasibility study, the best publication strategy is therefore **not** to maximize system breadth. The strongest paper would establish three results: first, a benchmark where “preference,” “mistake,” “exception,” and “change” are separately identifiable by construction; second, an ideal-feature experiment establishing whether precedent validation improves the contamination/adaptation frontier when criterion extraction is perfect; and third, a realistic LLM experiment showing how much of that advantage survives noisy criterion extraction. Everything else—German replication, extensive prompt optimization, broad model sweeps, conformal automation, human studies—should remain secondary. The proposal itself already anticipates this ideal-feature decomposition, which is methodologically sound. fileciteturn0file0

## Personalized feedback, RLHF, preference elicitation, and subjectivity

Standard RLHF learns a reward proxy from demonstrations or pairwise preferences and then optimizes a model against that proxy. Ouyang et al.’s InstructGPT pipeline is the canonical example: supervised demonstrations are followed by a preference-trained reward model and PPO. The paper established that human feedback can substantially alter model behavior, but it does **not** establish that observed human judgments faithfully represent stable individual preferences, nor does it model rater-specific mistakes or temporal change. Ouyang et al., “Training language models to follow instructions with human feedback,” *NeurIPS 2022*, arXiv:2203.02155. citeturn457261academia13

DPO replaces the explicit reward-model-plus-RL stage by directly optimizing the policy from preference pairs under a particular KL-regularized reward-model derivation. This simplifies preference optimization but leaves the semantic status of each preference untouched: a wrong, idiosyncratic, stale, or changing label is still an optimization target. Rafailov et al., “Direct Preference Optimization: Your Language Model is Secretly a Reward Model,” *NeurIPS 2023*, DOI 10.52202/075280-2338. Subsequent work shows that direct alignment methods can themselves exhibit overoptimization-like degradation, reinforcing the project’s concern that “learn from every correction” is not intrinsically safe. citeturn457261search0turn457261search2

Casper et al.’s survey remains a useful high-level justification because it catalogues reward misspecification, heterogeneous annotators, feedback quality, reward hacking, distribution shift, and oversight problems. It is a survey/position paper rather than an empirical demonstration of the project’s proposed solution, so it should support problem motivation rather than novelty. Casper et al., “Open Problems and Fundamental Limitations of Reinforcement Learning from Human Feedback,” arXiv:2307.15217. citeturn457261academia14

The personalized-alignment literature is now a direct comparator. Barreto et al. derive a PAC analysis for adaptive reward features and show empirically that individual preferences can be represented through combinations of shared reward features, with increasing benefits as rater heterogeneity grows. This is theoretically and empirically relevant to C1 because it provides a principled alternative to personalized natural-language instructions; it does not address mistakes versus preference change. Barreto et al., “Capturing Individual Human Preferences with Reward Features,” *NeurIPS 2025*. citeturn303033search16turn754719search0

Cai et al.’s **Meta Reward Modeling** is correctly cited in the proposal and was published at SIGIR 2026, pp. 110–121, DOI 10.1145/3805712.3809689. It meta-learns an initialization over reward-feature weights so an unseen user can be adapted from little feedback, and reports improved few-shot personalization. It is a particularly important C1 baseline or conceptual comparator because the proposal also targets rapid within-person adaptation, but MRM takes preference labels as evidence to be fitted rather than diagnosing isolated error versus drift. citeturn228693search3turn754719academia8

Variational preference learning similarly treats user reward functions probabilistically and uses uncertainty for personalization and active preference acquisition. It supports the claim that uncertainty-aware personalization can be data-efficient; its latent reward representation is not a human-editable rule document, and it assumes the preference data are observations of the user’s reward rather than a mixture of true preference and sporadic mistakes. “Personalizing Reinforcement Learning from Human Feedback with Variational Preference Learning,” *NeurIPS 2024*. citeturn303033search17

Shenfeld et al.’s reward factorization represents individual rewards as low-dimensional combinations of shared basis rewards and reports meaningful adaptation from about ten user interactions in their evaluated settings. This is a useful baseline against claims of sample efficiency, although the tasks and outputs differ substantially from ordinal grading. Shenfeld et al., “Language Model Personalization via Reward Factorization,” arXiv:2503.06358, 2025 preprint. citeturn754719academia11

The 2025–26 personalized-preference literature substantially raises the bar for C1. Dong et al. compare eight personalization methods across multiple datasets and find that method rankings depend strongly on the degree of user disagreement; importantly, personalization can also introduce safety misalignment. Choi et al.’s CoPL uses collaborative filtering and mixtures of LoRA experts for sparse user annotations, and MiCRo explicitly models preference heterogeneity as a mixture rather than one Bradley–Terry utility. These methods solve sparse personalization but not the project’s error/change diagnosis problem. citeturn931594search0turn931594search2turn931594search3

Two 2026 methods are especially close on *online* interaction. **CAPE** learns cross-preference structure offline and then performs Bayesian adaptive questioning for a cold-start user; its central contribution is that strategically chosen questions reveal substantially more about a latent preference profile than passive observation. **T-POP** formulates online test-time personalization as a dueling-bandit problem, selecting informative pairwise interactions while steering a frozen LLM. Both should be discussed explicitly because the proposal currently characterizes online preference learning too broadly as a gap. Bose et al., “Cold-Start Personalization via Bayesian Adaptive Questioning,” *ICML 2026*, PMLR 306:9295–9321; Qu et al., “T-POP: Test-Time Personalization with Online Preference Feedback,” *ICML 2026*, PMLR 306:102732–102750. citeturn228693search2turn228693search1

A useful extension is therefore to treat the teacher query not merely as a reactive yes/no confirmation but as an **active experimental intervention**. If \(Z_t\) is the current latent diagnosis—mistake, hidden rule, exception, or drift—the ideal query \(q\) approximately maximizes expected information gain per unit teacher effort:

\[
q_t^*=\arg\max_q
\frac{
H[p(Z_t\mid \mathcal H_t)]-
\mathbb E_{a\sim p(a\mid q,\mathcal H_t)}
H[p(Z_t\mid \mathcal H_t,q,a)]
}{
c(q)
}.
\]

That connects the project directly to Bayesian active preference learning, active pairwise query design, and the proposal’s workload objective. Muldrew et al. provide an LLM-specific active preference-learning treatment; Thekumparampil et al. study comparison-efficient ranking; CAPE supplies a particularly relevant modern Bayesian elicitation architecture. citeturn303033search2turn303033search5turn303033search4

The older IRL/CIRL analogy remains intellectually useful but should be handled carefully. Ng and Russell establish the inverse problem of recovering reward functions from behavior; Hadfield-Menell et al. formalize CIRL as a cooperative partial-information game in which a robot reasons about a human-held reward. Neither solves fallible, time-varying supervision, and IRL has deep identifiability problems: Armstrong and Mindermann show that observed behavior generally cannot uniquely reveal a reward/planner decomposition without strong assumptions. Thus the project’s contribution is not an “extension of CIRL” in a narrow algorithmic sense; it is better described as an interactive inference problem inspired by CIRL but centered on explicit rules, noisy feedback, and temporal versioning. citeturn303033search12turn303033search14

Recent work also directly undermines the habit of equating disagreement with noise. Zhang et al. construct a taxonomy of diverging human preferences and find substantial disagreement arising from underspecification and stylistic/value differences rather than simple error. NUTMEG similarly attempts to preserve systematic disagreement while filtering unreliable annotations. For the proposal, this motivates a three-level ontology: **legitimate stable preference**, **observation error**, and **temporal preference change**, rather than “signal versus noise.” citeturn931594search4turn819669search4

Reliability-Guided Preference Optimization (RGPO), published at ICML 2026, is one of the closest recent robustness competitors. It estimates annotator reliability and latent robust labels and weights preference optimization according to consensus. It is empirical and multi-annotator; it does not address one authoritative supervisor whose subjective standard is itself the target, so “latent truth” and “teacher intent” remain conceptually distinct. Huang et al., “Reliability-Aware LLM Alignment from Inconsistent Human Feedback,” *ICML 2026*, PMLR 306:48601–48620. citeturn931594search5

The project should also distinguish *preference prediction* from *behavioral transfer*. Personalized RewardBench reports that current personalized reward models remain imperfect even under benchmarked user-specific rubrics, while Rezk et al. argue that reward-model preference accuracy can correlate weakly with downstream personalized generation. This strongly supports C1’s decision to test the learned instructions by having a frozen LLM apply them on **held-out answers without retrieval**: that is a behavioral generalization test rather than a circular measure of how well the system reconstructs its own training labels. citeturn754719academia9turn754719academia10

| Research line | What it already solves | What it does **not** solve for this project | Recommended use |
|---|---|---|---|
| RLHF / DPO | Learns aggregate behavior from preferences | Does not distinguish mistake, hidden criterion, or drift | Conceptual baseline, not main implementation baseline |
| Personalized reward models | Learns individual heterogeneity from sparse data | Usually assumes observed feedback reflects the preference to learn | C1 competitor |
| CAPE / active preference learning | Chooses informative user questions | Typically stable latent preference; no precedent replay | Query-selection extension |
| T-POP / dueling bandits | Online few-shot personalization | Preference feedback is not diagnosed as fallible/drifting | Strong modern online comparator |
| RGPO / reliability modeling | Downweights inconsistent annotations | Multi-annotator latent-consensus framing differs from one authoritative rater | C2 robustness comparator |
| ICAI | Compresses preferences into readable principles | Offline; no temporal versioning or error diagnosis | Rule-induction baseline |
| CIRL / IRL | Formalizes learning a latent human objective | Non-identifiability; usually stable objective; no textual versioned rules | Formal motivation |

These distinctions are supported by the cited primary work rather than by a claim that the components themselves are unprecedented. citeturn457261search0turn228693search2turn228693search1turn931594search5turn457261academia12turn303033search12

## Educational scoring, rubrics, facets, anchors, and human raters

Short-answer grading is an unusually good testbed because it supplies ordinal judgments, repeated decisions within a prompt, explicit criteria, and large sets of naturally comparable responses. The project correctly avoids making educational validity claims from a purely simulated study; its value is that grading creates the repeated-precedent structure needed to study feedback diagnosis. fileciteturn0file0

The proposal’s ASAP-SAS and SciEntsBank choices cover complementary structures. ASAP-SAS provides many prompt-specific scored short answers; SciEntsBank arose from student-response analysis and includes fine-grained reference-answer facets that can be marked expressed, contradicted, or unaddressed. Dzikovska et al.’s SemEval-2013 Task 7 paper is the correct principal citation for the benchmark/task. Dzikovska et al., “SemEval-2013 Task 7: The Joint Student Response Analysis and 8th Recognizing Textual Entailment Challenge,” *SemEval 2013*, ACL Anthology S13-2045. citeturn496477search6turn496477search11

**The proposal’s reference [30] is indeed erroneous for SciEntsBank.** It cites Przepiórkowski et al., “Towards the National Corpus of Polish,” LREC 2008, which is unrelated to SciEntsBank. The error is visible in the attached bibliography itself. fileciteturn0file0 The SciEntsBank lineage should instead cite Dzikovska et al. 2013 and, if dataset provenance needs fuller treatment, the earlier Nielsen/Dzikovska student-answer/facet work referenced in the SemEval paper. citeturn496477search6turn496477search11

Traditional automated short-answer scoring remains a relevant baseline because a learned encoder can exploit task-specific labeled data without any explicit theory of the rater. Sung, Dhamecha, and Mukhi’s transformer pretraining work is a reasonable representative. The modern literature, however, shows that generic zero/few-shot LLM scoring is not automatically reliable: Chamieh, Zesch, and Giebermann found substantial limitations across short-answer datasets, particularly on domain-specific and reasoning-intensive items. Sung et al., *AIED 2019*, DOI 10.1007/978-3-030-23204-7_39; Chamieh et al., “LLMs in Short Answer Scoring,” *BEA 2024*. citeturn496477search3

Recent evidence makes rubric structure a key methodological issue rather than a mere prompting detail. Haque, Hettiachchi, and Beck’s rubric-guided decomposition improves agreement for a larger LLM on ASAP/SciEntsBank but can hurt a smaller model; their interpretability analysis also indicates that scores and rationales may be driven by prompt artifacts and can hallucinate rubric elements. That directly supports the project’s plan to verify quoted evidence and separately evaluate criterion-profile extraction. Haque et al., “Rubric-guided Prompting for Automatic Assessment Scoring,” *Learning @ Scale 2026*, DOI 10.1145/3774398.3811581. citeturn496477search0

RUSPAN is a new 2026 rubric-conditioned short-answer scorer that treats rubric spans as semantic label representations and introduces masking to improve transfer across rubrics. It is a strong **supervised scoring baseline** if implementation time permits, but it solves a different problem: predicting rubric levels robustly, not learning one teacher’s evolving rubric. Sun et al., “Rubric Spans are Label Representations: Joint LLM Encoding for Short Answer Scoring,” *EMNLP 2026*. citeturn496477search2

The proposal’s criterion-profile concept is particularly well supported by LLM-Rubric, which evaluates multiple dimensions and then calibrates those dimension-level judgments to individual human assessors. Hashemi et al. show that multidimensional LLM outputs can predict judge-specific overall ratings better than uncalibrated evaluation in their dialogue setting. This is empirical evidence for decomposing judgments before aggregation, but LLM-Rubric learns calibration parameters rather than editable personal instructions and does not address temporal drift. Hashemi et al., “LLM-Rubric,” *ACL 2024*, DOI 10.18653/v1/2024.acl-long.745. citeturn450384search8

RubricBench, published at ACL 2026, makes another important point: LLM-generated rubrics remain substantially weaker than expert-annotated atomic rubrics on deliberately difficult pairwise examples. This is directly relevant to the proposal’s plan to let an LLM propose instruction edits. Rule proposals should therefore be treated as hypotheses requiring replay and human confirmation, not as a trusted latent-rubric extractor. Zhou et al., “RubricBench: Aligning Model-Generated Rubrics with Human Standards,” *ACL 2026*, DOI 10.18653/v1/2026.acl-long.1439. citeturn450384search9

Example-based grading is also a genuine competitor. Choi, Tate, and Warschauer show in *Assessing Writing* that anchor papers can substantially improve LLM–human agreement, and that coverage across the scoring continuum matters. Their result is not about short answers or dynamic personal standards, but it gives strong empirical motivation for an “anchor-only” baseline and makes the proposal’s claim that cases should be selected by criterion structure—not merely semantic similarity—especially testable. Choi et al., “Anchor is the key,” *Assessing Writing* 69 (2026), 101053, DOI 10.1016/j.asw.2026.101053. citeturn754719search7

The 2026 IRT analysis by Cong et al. is especially useful for evaluation design. Across 17 open-weight models on SciEntsBank and Beetle, they show that aggregate kappa/F1 obscures large differences in how performance falls with response difficulty, with difficult cases disproportionately collapsing toward an intermediate category. The project should therefore report performance stratified by estimated item/response difficulty, not just overall QWK/MAE. Cong et al., “Estimating LLM Grading Ability and Response Difficulty in Automatic Short Answer Grading via Item Response Theory,” *BEA 2026*, DOI 10.18653/v1/2026.bea-1.19. citeturn496477search1

Human-rater measurement theory is even more central to C2. Linacre’s many-facet Rasch framework models separable facets such as examinee ability, item difficulty, and rater severity, making it the classic psychometric formalism for disentangling systematic rater effects. Its limitation for this project is structural: MFRM is usually applied retrospectively with crossed or sufficiently connected rating designs, whereas case-validated instruction learning wants useful evidence from one rater and very few cases. The proposal should retain MFRM as a statistical comparator or late-stream diagnostic, not imply it solves the online problem. fileciteturn0file0

Recent rating-order and drift work strengthens the ecological realism of simulated changes. Huang’s 2023 IRT treatment explicitly models rating-order effects, while operational scoring research has long examined calibration and rater drift as time-dependent changes in rubric application. These literatures justify simulated severity drift, fatigue/order effects, and periodic recalibration, but they do not establish that any specific simulated event distribution is realistic for teachers grading short answers. That realism must eventually be validated with humans. citeturn496477search8turn496477search9

The proposal should distinguish **rater drift** from **conceptual evolution of the intended standard**. In operational measurement, drift is often considered undesirable departure from a fixed scoring standard and calibration tries to suppress it. In this project, some changes are normatively legitimate because the teacher remains the final authority. That normative difference is essential: the system is not trying to restore an external “true rubric” whenever the teacher changes, but to determine whether the teacher intends the change to persist.

A useful formalization borrows from many-facet models while preserving the project’s individualized standard:

\[
\operatorname{logit}\Pr(Y_{it}\ge k)
=
\theta_i-\beta_{qk}-\rho_t
+\sum_j w_{jt}z_{ij}
+\sum_{j<\ell}\gamma_{j\ell,t}z_{ij}z_{i\ell},
\]

where \(\rho_t\) can represent transient severity/fatigue while \(w_{jt}\) and \(\gamma_{j\ell,t}\) encode the teacher’s substantive criterion weights and interactions. An isolated error changes neither; a severity episode changes \(\rho_t\); a genuine standard change modifies \(w_t\), thresholds, or interactions. This decomposition provides a transparent simulation model against which the LLM-based loop can be tested.

## Rules, precedents, noisy labels, nonstationarity, and consistency constraints

The project’s natural-language instruction component has strong precedents. Inverse Constitutional AI (ICAI) explicitly treats preference interpretation as compression: find a compact set of principles that enables an LLM to reconstruct observed pairwise judgments. Its experiments on synthetic and real preference datasets support the feasibility of recovering readable principles, but ICAI is offline and does not decide whether particular labels are erroneous, stale, exceptional, or produced under a different version of the standard. Findeis et al., “Inverse Constitutional AI: Compressing Preferences into Principles,” arXiv:2406.06560. citeturn457261academia12

ProTeGi and DSPy establish that prompts/instructions can themselves be optimized systematically. ProTeGi converts errors into textual “gradients” and searches prompt edits; DSPy treats LM pipelines declaratively and compiles prompts/examples against metrics. Neither framework gives instruction edits the semantic lifecycle proposed here—scope, status, version, replay, contradiction review—so they are best used as optimization baselines for C1 rather than as claimed antecedents of C2. The proposal’s citations to Pryzant et al. 2023 and Khattab et al. 2023 are appropriate. fileciteturn0file0

EvalGen/“Who Validates the Validators?” is closer conceptually than many grading papers. Shankar et al. show that users refine evaluation criteria through judging outputs, describe “criteria drift,” and build a mixed-initiative system that uses human judgments to align evaluator implementations. The crucial distinction is that EvalGen exploits feedback to improve criteria but does not maintain the proposal’s explicit ontology of human mistake versus exception versus standard change with retrospective case replay. Shankar et al., *UIST 2024*, DOI 10.1145/3654777.3676450. citeturn738535search7

GradeHITL is also a legitimate close baseline. It asks human experts questions and dynamically refines grading rubrics, demonstrating that interactive human input can improve LLM-based grading. Its published TALE 2025 citation and DOI in the proposal are verifiable: DOI 10.1109/TALE66047.2025.11346771. It still assumes human answers should refine the rubric, rather than testing each correction against prior personal precedent. citeturn738535search1turn738535search5

The noisy-label literature clarifies both the promise and the limits of C2. Frenay and Verleysen’s classic survey distinguishes common noise assumptions and robust-learning strategies; modern work goes further by modeling instance- and annotator-dependent transition processes. Such models are useful when enough repeated/crossed labels exist, but they are poorly matched to the project’s single-supervisor cold-start regime. fileciteturn0file0 citeturn819669search1

Nguyen, Ibrahim, and Fu provide the most consequential theoretical result for the proposal: with a general instance-dependent confusion/outlier process, one annotator alone is insufficient for identifying both the clean classifier and outliers; multiple independent annotators restore identifiability under their assumptions. The project therefore cannot claim general identification from precedent alone. Its contribution must be conditional on extra structure: repeated equivalent cases, monotonic criterion profiles, persistence, explicit teacher responses, bounded mistake models, or controlled interventions. Nguyen et al., “Noisy Label Learning with Instance-Dependent Outliers: Identifiability via Crowd Wisdom,” *NeurIPS 2024*. citeturn819669search3

NUTMEG makes an orthogonal point: annotator disagreement can contain both systematic perspective and genuine noise. Its Bayesian structure uses annotator-background information to preserve stable disagreement while filtering lower-quality annotations. This suggests a future multi-teacher extension in which individual standards are modeled hierarchically rather than collapsed to consensus. Ivey, Gauch, and Jurgens, “NUTMEG,” *EMNLP 2025*. citeturn819669search4

EffiARA is cited somewhat ambiguously in the proposal. The 2025 ACL Demonstrations paper is indeed “Efficient Annotator Reliability Assessment with EffiARA,” DOI 10.18653/v1/2025.acl-demo.52, but the empirical reliability-weighting results are more directly associated with the related NAACL Findings paper on reliability-aware sample weighting. EffiARA remains a multi-annotator reliability framework, not evidence that one can reliably infer a single person’s mistakes online. citeturn738535search4turn738535search3

For nonstationarity, standard concept-drift work establishes the taxonomy and adaptation problem but not the meaning of a shift. Gama et al.’s survey remains foundational; Altamirano, Briol, and Knoblauch’s robust BOCPD is well matched to residual monitoring because it improves robustness to model misspecification/outliers while retaining online changepoint inference. Both should remain C2 detection baselines. fileciteturn0file0

The newer literature offers stronger alternatives. WATCH uses weighted conformal test martingales for online monitoring with false-alarm control and can distinguish some harmful concept shifts from manageable covariate shifts. Conformal CUSUM gives another anytime-valid sequential framework. These methods are attractive additions because false warning rates are critical to teacher workload and trust. Prinster et al., “WATCH,” *ICML 2025*, PMLR 267:49830–49859; Vovk, Nouretdinov, and Gammerman, “Validity and efficiency of the conformal CUSUM procedure,” PMLR 266, 2025. citeturn790076search3turn790076search5

Gafni, Iyengar, and Zeevi’s 2026 theory is especially relevant to the contamination/adaptation-delay framing. They show that with multiple change points, aggressive classical detection can incur severe regret, and their Anytime Tracking CUSUM deliberately ignores sufficiently small changes while reacting quickly to consequential ones; they derive information-theoretic lower bounds. This supports evaluating a **Pareto frontier between adaptation delay and false/change alarms** rather than optimizing detection F1 alone. Gafni et al., “The Cost of Learning Under Multiple Change Points,” *ICML 2026*, PMLR 306:32542–32580. citeturn790076search1

A principled latent-state model would therefore be

\[
Z_t\in\{\text{stable},\text{mistake},\text{exception},
\text{hidden-criterion},\text{drift}\},
\]

with hazard model

\[
p(P_t\mid P_{t-1})=
(1-h_t)\,\delta_{P_{t-1}}+
h_t\,K(P_t\mid P_{t-1}),
\]

and a separate observation model for mistakes. The precedent checks then become informative likelihood factors rather than ad hoc rules. For example,

\[
\log
\frac{
p(Z_t=\text{drift}\mid e_{1:t})
}{
p(Z_t=\text{mistake}\mid e_{1:t})
}
=
\log\frac{\pi_D}{\pi_M}
+
\sum_{\tau\le t}
\log
\frac{p(e_\tau\mid D)}{p(e_\tau\mid M)}.
\]

Persistence naturally increases the drift posterior; a single contradiction can remain ambiguous; explicit teacher confirmation produces a high-likelihood intervention. This formalization would make the “evidence ladder” statistically interpretable without requiring the initial implementation to perform full Bayesian inference.

The proposal’s equivalence and dominance constraints are also well grounded but need precise semantics. If profiles \(z(x)\in\{0,\frac12,1\}^d\), define equivalence

\[
x_i\sim_I x_j
\iff
z_I(x_i)=z_I(x_j)
\]

and dominance

\[
x_i\succeq_I x_j
\iff
z_{Ik}(x_i)\ge z_{Ik}(x_j)\quad\forall k.
\]

A monotone grading standard must satisfy

\[
x_i\succeq_I x_j \Rightarrow P_I(x_i)\ge P_I(x_j).
\]

Preference-learning work shows that explicitly imposing monotonicity can improve learning efficiency and robustness, and newer comparison-based theory emphasizes that many flexible preference models lack monotonic guarantees. citeturn450384search0turn450384search1turn450384search2

But those constraints only hold relative to **complete** criterion representations. A dominance violation has at least four possible causes: inconsistent teacher judgment, incomplete criterion extraction, an unmodeled interaction between criteria, or a genuinely non-monotone preference. Therefore dominance should be treated as **evidence prompting diagnosis**, exactly as the proposal intends, not as automatic proof of teacher error.

LLM-side relational consistency is itself nontrivial. Empirical work shows position bias, poor transitivity, and sensitivity to irrelevant alternatives in LLM rankings, while the 2026 consistency survey argues that consistency metrics often confound correctness, uncertainty, and constrained generation. Thus reversed-order comparisons and repeated sampling are good checks, but the paper should avoid claiming that invariance or self-consistency certifies correctness. citeturn450384search11turn450384search4turn450384search5

This becomes particularly important for rationales. Parcalabescu and Frank show that many explanation “faithfulness” tests are actually output-level self-consistency tests, not evidence that the explanation exposes the model’s internal causal reasoning. FaithLM develops an intervention-based approach in which contradicting explanation content should shift the prediction if that content is causally relevant. For the project, quoted spans can legitimately be called **verifiable evidence citations**; model-generated rationales should not be called faithful reasoning unless separately tested. citeturn308373search10turn308373search9

A compact research-gap matrix is therefore:

| Capability | Personalized RM | Noisy-label / rater models | Drift detector | ICAI / prompt induction | HITL grading | Proposed loop |
|---|---:|---:|---:|---:|---:|---:|
| One-person personalization | ✓ | sometimes | ✗ | possible | ✓ | ✓ |
| Human-readable learned rules | usually ✗ | ✗ | ✗ | ✓ | ✓ | ✓ |
| Sparse online adaptation | increasingly ✓ | weak | ✓ | usually ✗ | ✓ | ✓ |
| Models isolated human mistakes | usually ✗ | ✓ | outliers only | ✗ | usually ✗ | **target** |
| Models genuine standard change | rarely | rarely | ✓ detection | ✗ | implicit | **target** |
| Distinguishes error vs change semantically | ✗ | generally not | ✗ | ✗ | ✗ | **target** |
| Case precedent as explicit evidence | sometimes retrieval | weak | ✗ | ✗ | sometimes | ✓ |
| Replay after rule edits | ✗ | ✗ | ✗ | usually ✗ | not standard | ✓ |
| Human resolves contradictions | rarely | ✗ | ✗ | optional | ✓ | ✓ |
| Formal guarantees of identification | limited / conditional | conditional | some change-detection guarantees | no | no | **not yet; should be conditional** |

The last row is crucial: the proposal should promise empirical characterization and conditional guarantees, not universal identification. citeturn819669search3turn303033search1turn790076search1

## Human–AI decision making, uncertainty, evaluation, and governance

The teacher-as-final-decision-maker architecture is supported by the human-AI teaming literature, but human oversight should not be equated with safety merely because a human clicks “confirm.” Automation bias and inappropriate reliance can persist even when humans formally retain authority. Recent experiments find that AI advice can alter human judgments and that warnings emphasizing error risk can reduce—but not eliminate—such effects. citeturn308373search0turn308373search2

This changes how the warning interface should be evaluated. A warning can improve C2 detection metrics while simultaneously biasing the teacher toward the system’s interpretation of precedent. The follow-on human study should therefore randomize at least: no warning, neutral inconsistency notice, evidence-only display, and evidence plus AI diagnosis. Outcomes should include correction accuracy, independent teacher judgment before seeing the AI, reversal rate, verification time, and post-warning trust. The automation-bias literature emphasizes that explanation alone is not a reliable antidote and that active verification may be more effective than passive transparency. citeturn308373search1turn308373search3

For the simulation study, “teacher effort” should go beyond an unweighted action count. A defensible model is

\[
C_T=\sum_a c_aN_a+
\lambda_1 T_{\text{review}}+
\lambda_2 N_{\text{context switches}}+
\lambda_3 N_{\text{false alarms}},
\]

with sensitivity analysis over \(c_a\) and the \(\lambda\)'s. A false alarm should probably cost more than a routine confirmation because it requires comparison and can perturb the teacher’s judgment. The proposal already plans sensitivity analysis; the literature on active querying reinforces the value of optimizing information gained per unit interaction cost. citeturn303033search2turn303033search4

Risk-controlled automation belongs appropriately in the follow-on rather than the core feasibility study. Angelopoulos et al.’s conformal risk-control framework and Gibbs and Candès’ adaptive conformal inference provide foundations for distribution-free or shift-adaptive uncertainty control under specified assumptions. Newer SCoRE and LEC methods directly target the risk among **selected/accepted** predictions, which is closer to a future “automate routine grades, defer risky cases” design. citeturn738535academia8turn308373search6

Learning-to-defer offers another follow-on formulation: choose whether the machine or human should decide, minimizing system loss rather than model loss alone. Hemmer et al. and Mozannar et al. are appropriate proposal citations; newer work shows that identifying which expert to defer to becomes difficult in multi-expert settings. That is important for any future multiple-rater extension. citeturn308373search8

The evaluation design should use **event-centric and stream-centric measures**, not only grade agreement. For grade alignment, QWK is reasonable for ordinal scores but should be accompanied by MAE and per-grade confusion; QWK is prevalence-sensitive and should not be overinterpreted as intrinsic reliability. Cong et al.’s IRT analysis supports stratification by response difficulty. citeturn496477search1

For C2, report precision/recall/F1 **per event type**, but also: detection delay conditional on true event magnitude; contamination area under the curve after isolated errors; false warning rate per 100 cases; fraction of old valid cases unnecessarily reopened; and unresolved-case rate. For abrupt drift at \(\tau\),

\[
\mathrm{Delay}=\hat\tau-\tau,
\]

while gradual drift should be scored against the interval in which the latent standard moves rather than a single arbitrary changepoint. Drift methods and modern sequential-monitoring work emphasize that delay and false-alarm control are inseparable. citeturn790076search1turn790076search3turn790076search6

The personalization test should be hierarchical. C1 should compare teacher-specific instructions against: official rubric, another teacher’s inferred instructions, pooled-teacher instructions, teacher-specific anchors, teacher-specific long context, ICAI/principle compression, and a compact parametric personalized model. The decisive statistic is not merely that \(I_u\) beats the rubric but that

\[
L(G(\cdot;I_u),P_u)
<
L(G(\cdot;I_v),P_u),\quad v\neq u,
\]

across **held-out teachers and held-out answers**. This is precisely where modern personalized reward work provides strong comparators. citeturn303033search16turn754719academia8turn228693search0

Because teacher streams share answers, statistical inference should preserve paired structure. For answer-level metrics, use paired bootstrap or cluster bootstrap by prompt and teacher; for stream-level outcomes such as contamination and adaptation delay, use stream-level bootstrap over independently generated teacher/event seeds. Claims across many conditions should be supported by effect sizes and uncertainty intervals rather than isolated \(p\)-values. The proposal’s commitment to repeated runs and uncertainty intervals is therefore well placed. fileciteturn0file0

Simulation validity is the biggest external-validity risk. Using a different LLM family for the simulated teacher helps reduce direct model coupling but does not make the simulator human-like. The rule-based SciEntsBank simulator is therefore unusually valuable: it can tell whether success depends on an LLM simulator “speaking the same conceptual language” as the grader. The strongest paper should report results separately for rule-based teacher, LLM teacher, silent teacher, and ideal-feature teacher; pooling them would obscure failure modes. fileciteturn0file0

Leakage should be treated more rigorously than “new hidden rules prevent memorized grades from helping.” A model may still know the original question, reference answer, or benchmark label distribution. That does not directly reveal the simulated teacher’s new subjective rules, but it can simplify criterion extraction. Report at least one contamination-resistant condition created by paraphrasing prompts/reference answers or using a locally constructed synthetic facet task, while preserving benchmark-based experiments for comparability.

The proposed invariance tests are worth retaining. CheckList established behavioral testing through controlled perturbations; newer grading work shows that rubric wording itself can create artifacts. Useful metamorphic tests include irrelevant student names, formatting, response-order reversal, answer-length padding that adds no semantic criterion content, rubric-clause order permutations, and semantically equivalent paraphrases. Ribeiro et al., “Beyond Accuracy: Behavioral Testing of NLP Models with CheckList,” *ACL 2020*, DOI 10.18653/v1/2020.acl-main.442; recent rubric-artifact work gives additional justification. citeturn450384search7

Governance claims need updating from the submitted proposal. Under the EU AI Act as amended in 2026, systems used in education for evaluating learning outcomes remain an Annex III high-risk category, but the application date for the relevant high-risk requirements was extended to **2 December 2027**, not 2 August 2026. Article 14 retains the requirement that high-risk systems be designed for effective human oversight. The Digital Omnibus regulation entered into force on 27 July 2026 and altered the timeline. citeturn605183search1turn605183search3turn295409search1

Accordingly, the proposal’s statement that “the EU AI Act’s obligations for high-risk systems are entering into application” was reasonable when written but should now be made precise: the Act is generally applicable from 2 August 2026, while the Annex III high-risk rules relevant to educational assessment apply from 2 December 2027. citeturn605183search4turn605183search6

For Switzerland, the proposal’s description of a sector-specific direction remains broadly accurate but is no longer current in detail. Switzerland signed the Council of Europe AI Framework Convention on 27 March 2025; as of late October 2026, the Federal Council reported ongoing implementation work, with legally binding proposals focusing on transparency, data protection, non-discrimination, supervision, and risk assessment and a consultation scheduled for spring 2027. Switzerland still does not have a single overarching AI act equivalent to the EU AI Act. citeturn295409search8turn295409search6turn295409search4

For the funding application, these legal facts should motivate traceability, oversight, and auditable rule histories, but **should not be presented as evidence that the proposed mechanism is legally compliant**. Compliance is a legal/system-level determination involving intended purpose, provider/deployer roles, data governance, risk management, documentation, human oversight, and other obligations beyond the algorithm itself. citeturn295409search1turn605183search8

## Research gaps, novelty risks, baselines, and an implementable methodology

The project’s strongest research gap is now narrower and more rigorous than the current prose suggests:

> Existing work can personalize preferences, actively elicit them, compress them into rules, estimate annotation reliability, and detect temporal drift. What remains poorly studied is **interactive inference of an individual authoritative supervisor’s intended, changing standard when each observed feedback item may itself be erroneous**, with explicit human adjudication and retrospective consistency testing of a human-readable standard.

That statement survives the 2026 literature surveyed here. citeturn228693search1turn228693search2turn931594search5turn457261academia12turn790076search1

The biggest priority/novelty risks are these. First, online personalization itself is no longer a novelty because CAPE, T-POP, MRM, reward-factorization methods, and other personalized alignment work address sparse-user adaptation. citeturn228693search2turn228693search1turn754719academia8turn303033search16 Second, readable rule induction is not novel because ICAI and rubric-generation work already target interpretable preference principles. citeturn457261academia12turn450384search10 Third, disagreement-aware reliability modeling is advancing rapidly; RGPO and NUTMEG mean the paper must not imply that preference-learning systems uniformly treat every observed label identically. citeturn931594search5turn819669search4 Fourth, automated rubric generation and rubric-conditioned scoring are becoming active benchmark areas, notably RubricBench and RUSPAN. citeturn450384search9turn496477search2 Fifth, strong theoretical non-identifiability results make an unconditional “distinguishes mistakes from drift” claim vulnerable. citeturn819669search3turn303033search1

The novelty claim should therefore center on **case validation + temporal rule lifecycle + human-confirmed diagnosis + replay**, and on the benchmark that makes contamination versus adaptation measurable.

The baseline set should also be pruned and modernized. For C1, retain static rubric; anchors; embedding/case retrieval; long-context past cases; ICAI; ProTeGi/DSPy or one optimized-prompt baseline; GradeHITL/criteria updating; one learned personalized reward/utility model; and one supervised scorer. For C2, retain residual outlier detection, robust BOCPD, one conformal/sequential monitor such as WATCH or conformal CUSUM, LLM direct consistency judge, accept-all updates, and RGPO-inspired reliability weighting where the simulation contains multiple ratings. This is more informative than implementing many weakly differentiated baselines. citeturn754719search7turn457261academia12turn738535search1turn790076search3turn931594search5

A useful ablation hierarchy is:

1. full system;
2. no precedent validation;
3. no replay after instruction edits;
4. no criterion profiles—embedding retrieval only;
5. no active questions;
6. no versioning—latest rule only;
7. no persistence evidence—single-event decisions;
8. ideal criterion profiles versus LLM-extracted profiles;
9. explicit comments versus silent teacher;
10. LLM rule induction versus oracle true rule edits.

This directly maps failures to the claimed mechanisms rather than treating the entire agent loop as a black box.

The benchmark should factorially vary **teacher heterogeneity**, **mistake rate**, **error autocorrelation**, **drift size**, **drift speed**, **rule discoverability**, **criterion-profile noise**, **precedent density**, and **comment availability**. Do not vary everything in the confirmatory experiment: calibrate ranges in pilot work, then preregister or freeze a manageable grid. At minimum, report performance as a function of mistake rate and drift magnitude, because those axes determine the core impossibility region.

A particularly informative theoretical/empirical design is to define a **diagnosability phase diagram**. Let \(\epsilon\) be isolated error probability, \(\Delta\) the magnitude of a true change, \(m\) the number of comparable precedents, \(q\) the number of teacher queries, and \(e\) criterion-profile error. Estimate

\[
D(\epsilon,\Delta,m,q,e)
=
\Pr(\widehat Z=Z).
\]

The main scientific result then becomes not just “our method wins,” but **where accurate diagnosis is possible and how many precedents/questions are needed**. This turns the project’s principal limitation into a contribution.

For gradual drift, avoid forcing each stream into a single changepoint. Let teacher parameters evolve as

\[
w_t=w_{t-1}+\eta_t,\qquad
\eta_t\sim\mathcal N(\mu_t,\Sigma),
\]

or via a controlled interpolation

\[
w_t=(1-\alpha_t)w^{(0)}+\alpha_t w^{(1)}.
\]

Then measure tracking error

\[
\frac1T\sum_t
d(\widehat P_t,P_t)
\]

plus lag relative to \(\alpha_t\). This cleanly separates slow standard evolution from abrupt events.

The **ideal-feature condition should be the first diagnostic research milestone after the synthetic workflow is working**, and perhaps the first paper figure. If the method cannot separate mistakes and drift when supplied true criterion profiles and exact comparable cases, better LLM extraction alone cannot fix that failure. Comparing the ideal-feature and realistic conditions helps isolate the contribution of extraction error. That decomposition is one of the proposal’s strongest methodological choices. fileciteturn0file0

The 500-hour roadmap is feasible only with disciplined scope. A realistic allocation is approximately: 100–120 hours for dataset adapters, deterministic simulators, event injection, and fixed evaluation; 70–90 hours for baseline implementations; 120–140 hours for the state store, criterion profiles, contradiction tests, replay, and instruction editing; 60–70 hours for diagnosis/querying and ideal-feature experiments; 70–90 hours for final experiments/ablation/statistics; 40–50 hours for paper/release. The German SAF replication should be dropped automatically unless the ideal-feature and end-to-end main experiments are complete. That remains consistent with the proposal’s stated 500-hour scope. fileciteturn0file0

A minimal publishable algorithm could be:

\[
\textbf{Input: }I_t,D_t,H_t,x_t
\]

Generate criterion profile \(\hat z_t\), retrieve cases by profile similarity plus rule scope, and predict \(\hat y_t\). If the teacher confirms, add the case. If not, compute evidence scores:

\[
E_t=
(E_\text{rule},
E_\text{equiv},
E_\text{dom},
E_\text{comment},
E_\text{persist},
E_\text{drift}).
\]

Form a small candidate diagnosis set and either ask one targeted question or display the strongest conflicting precedent. The teacher assigns a resolution \(r_t\). Only then generate a minimal rule edit \(\Delta I_t\). Replay active cases; any changed prediction becomes a review candidate rather than being silently relabeled. This is simple enough to implement and exactly matches the research claim.

Rule compression should be conservative. A candidate compressed instruction set \(I'\) should optimize something like

\[
J(I')
=
L_{\mathrm{replay}}(I')
+\lambda_1 |I'|
+\lambda_2 \operatorname{Instability}(I',I)
+\lambda_3 \operatorname{ScopeAmbiguity}(I'),
\]

subject to no unresolved increase in contradiction on validated cases. That gives “compactness” and “stability” operational definitions rather than subjective rubric-quality scores.

The **evaluation should not rely on an LLM-only oracle**. Start the build with an LLM applying versioned private rules and returning a validated grade. In the study, compare this with deterministic facet-to-grade controls, where the latent score is known by construction, and with LLM grades plus externally injected perturbations. A pre-perturbation LLM score identifies the effect of the injection; it is not guaranteed to be the score a correct application of the rules would produce. These conditions answer complementary questions about diagnosis and language-interface robustness. fileciteturn0file0

For sample size, the main unit of replication for C2 is the **teacher stream/event sequence**, not the individual answer, because answers within a stream share rules and event history. Generate enough independent streams to produce stable confidence intervals for each condition, and use paired seeds across methods so every method sees identical intended grades and perturbations. This is more statistically efficient and avoids pseudo-replication.

## Unanswered questions, failure modes, and recommended extensions

The deepest unresolved issue is **normative intent**. If a teacher makes the same “mistake” repeatedly, at what point has it become the teacher’s actual standard? Persistence alone cannot decide that philosophical question. The proposal resolves it appropriately by making the teacher authoritative, but the benchmark must define “intended standard” independently so that evaluation is not circular. In simulation that is possible because latent rules are known; in human studies it will require explicit retrospective elicitation or repeated adjudication.

A second failure mode is **hidden dimensions masquerading as inconsistency**. If two cases appear equivalent under the extracted criterion profile but the teacher distinguishes them for a legitimate omitted reason, the system may wrongly accuse the teacher of inconsistency. This is why equivalence violations should generate “possible missing criterion” as a first-class diagnosis, and why the ideal-feature condition is essential.

Third, natural-language instructions may be **behaviorally unstable across LLMs and prompt contexts**. A rule can be readable to humans yet not reliably executable by a small frozen model. RubricBench, LLM grading studies, and consistency work all suggest separating *semantic quality of the inferred rule* from *execution fidelity of the grader*. citeturn450384search9turn496477search0turn450384search4 A useful three-way decomposition is therefore:

\[
\text{final error}
=
\text{rule-inference error}
+
\text{criterion-extraction error}
+
\text{rule-execution error}
\]

with interactions acknowledged rather than assuming additivity.

Fourth, precedents can create **path dependence**. An early erroneous case that is incorrectly validated can become evidence against future correct feedback, producing self-reinforcing contamination. This is more dangerous than ordinary noisy-label learning because the error becomes both a training target and an argument in future adjudication. Stress tests should deliberately insert early high-leverage mistakes and measure how many later interactions are required to recover.

Fifth, the system can become **overconservative**. If replay requires every new rule to preserve every old case, genuine standard change will be blocked unless versioning works correctly. The right invariant is not “all historical cases retain their old predictions under the newest rule,” but “cases valid under the *same active standard version* remain consistent.” A genuine change should produce a new version \(I^{(v+1)}\), with old cases either re-adjudicated or explicitly attached to \(I^{(v)}\). This should be reflected in code and evaluation.

Sixth, “pending” cases create a potential **selective-evidence bias**. The proposal correctly states that pending cases are excluded from evidence but included in evaluation. Add a secondary metric measuring pending-set difficulty and event composition, because a system that postpones every difficult contradiction could obtain apparently clean internal consistency. fileciteturn0file0

Seventh, simulated teacher comments risk **information leakage**. If a teacher says “I am changing the standard,” detection becomes trivial. Separate conditions should therefore include no comment, ambiguous natural comment, criterion-specific comment without event label, and explicit event revelation. The primary C2 result should rely on the first two.

Eighth, the “length bias” condition should be normatively labeled carefully. A teacher preference for elaboration can be legitimate in one rubric and undesirable in another. The simulator can call it a **hidden criterion correlated with length**, while fairness analysis can separately test whether it conflicts with declared invariances. The system detects inconsistency or undisclosed criteria; it cannot infer moral unfairness merely from statistical association.

Ninth, multilingual transfer may change more than surface language. Rubric semantics, expected answer style, lexical richness, and small-model capability can all shift. SAF is useful as a first replication, but one German subset would not establish multilingual generality. Filighera et al.’s bilingual short-answer feedback dataset is a suitable starting point, not a multilingual-validity proof. fileciteturn0file0

Tenth, future multiple-rater work should not simply average people. A hierarchical model is more appropriate:

\[
w_{u,t}=w_0+b_u+d_{u,t},
\]

where \(w_0\) captures shared institutional criteria, \(b_u\) stable personal deviations, and \(d_{u,t}\) temporal deviation. This links many-facet measurement, personalized alignment, and perspectivist annotation instead of forcing consensus. Recent disagreement-aware NLP work strongly supports preserving structured differences among annotators. citeturn819669search5turn931594search4

Finally, a future risk-controlled version should calibrate **team decisions**, not model confidence alone. A system should defer not whenever the model is uncertain in isolation, but whenever expected team loss with teacher review is lower than expected loss of automated action plus review cost. Selective risk-control and learning-to-defer methods provide the formal building blocks, but nonstationarity means guarantees need explicit recalibration or adaptive conformal machinery. citeturn738535academia8turn308373search6turn790076search3

## Prioritized reading list and verified references

**Highest-priority papers for positioning the contribution.** Shankar, S., Zamfirescu-Pereira, J. D., Hartmann, B., Parameswaran, A. G., & Arawjo, I. (2024). “Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences.” *UIST 2024*. DOI: 10.1145/3654777.3676450. This is probably the most important conceptual neighbor: criteria co-evolve with judgments and humans iteratively align evaluators, but the work does not diagnose human mistakes against personal precedent or maintain temporal rule versions. citeturn738535search7

Findeis, A., Kaufmann, T., Hüllermeier, E., Albanie, S., & Mullins, R. (2024). “Inverse Constitutional AI: Compressing Preferences into Principles.” arXiv:2406.06560. Empirically shows that preference data can be compressed into readable principles and reconstructed by an LLM; it is offline and does not distinguish unreliable labels from changing standards. citeturn457261academia12

Qu, Z. et al. (2026). “T-POP: Test-Time Personalization with Online Preference Feedback.” *ICML 2026*, PMLR 306:102732–102750. It provides a direct modern baseline for online personalization and active pairwise feedback; it assumes feedback is preference evidence rather than an observation requiring diagnosis. citeturn228693search1

Bose, A. et al. (2026). “Cold-Start Personalization via Bayesian Adaptive Questioning.” *ICML 2026*, PMLR 306:9295–9321. CAPE formalizes cold-start personalization as Bayesian adaptive questioning and is the best methodological source for improving the proposal’s query-selection policy. It does not model drifting or erroneous supervisors. citeturn228693search2

Huang, J. et al. (2026). “Reliability-Aware LLM Alignment from Inconsistent Human Feedback.” *ICML 2026*, PMLR 306:48601–48620. RGPO explicitly handles unreliable and inconsistent preference labels, making it a crucial novelty comparator; its latent-consensus, multi-annotation framing is different from learning one authoritative person’s changing subjective standard. citeturn931594search5

Nguyen, T., Ibrahim, S., & Fu, X. (2024). “Noisy Label Learning with Instance-Dependent Outliers: Identifiability via Crowd Wisdom.” *NeurIPS 2024*. Theoretical and empirical; demonstrates an important non-identifiability regime for single-annotator instance-dependent noise. This paper should directly motivate a conditional, rather than universal, version of C2. citeturn819669search3

Gafni, T., Iyengar, G., & Zeevi, A. (2026). “The Cost of Learning Under Multiple Change Points.” *ICML 2026*, PMLR 306:32542–32580. Theoretical and empirical; establishes information-theoretic limits and a nearly minimax approach that trades off reacting to meaningful shifts against ignoring small ones. It gives the project a principled language for contamination versus adaptation delay. citeturn790076search1

**Core personalization and preference-learning sources.** Ouyang, L. et al. (2022). “Training language models to follow instructions with human feedback.” *NeurIPS 2022*. arXiv:2203.02155. Canonical empirical RLHF pipeline; assumes preference labels are training supervision and does not model single-rater subjectivity or drift. citeturn457261academia13

Rafailov, R. et al. (2023). “Direct Preference Optimization: Your Language Model is Secretly a Reward Model.” *NeurIPS 2023*. DOI: 10.52202/075280-2338. Theoretical derivation plus empirical validation of direct preference optimization; simplifies training but does not solve feedback validity. citeturn457261search0

Casper, S. et al. (2023). “Open Problems and Fundamental Limitations of Reinforcement Learning from Human Feedback.” arXiv:2307.15217. Broad survey/position paper cataloguing shortcomings of RLHF and oversight; useful motivation but not evidence for the proposed mechanism. citeturn457261academia14

Barreto, A. et al. (2025). “Capturing Individual Human Preferences with Reward Features.” *NeurIPS 2025*. Theoretical PAC analysis plus experiments showing benefits from adaptive reward features under preference heterogeneity. It assumes stable individual preferences rather than error/change separation. citeturn303033search16

Cai, H. et al. (2026). “One Adapts to Any: Meta Reward Modeling for Personalized LLM Alignment.” *SIGIR 2026*, 110–121. DOI: 10.1145/3805712.3809689. Meta-learning enables fast reward adaptation to unseen users with sparse feedback; it is a direct competitor for few-shot personalization but not temporal error diagnosis. citeturn228693search3

Dong, Y. R., Hu, T., Liu, Y., Üstün, A., & Collier, N. (2025). “When Personalization Meets Reality: A Multi-Faceted Analysis of Personalized Preference Learning.” *Findings of EMNLP 2025*. Empirical evaluation of multiple personalization methods, including safety and divergence effects. It reinforces that “better personalization” is not automatically better along all normative dimensions. citeturn931594search0

Zhang, M. J. et al. (2025). “Diverging Preferences: When do Annotators Disagree and do Models Know?” *ICML 2025*, PMLR 267. Empirically separates sources of annotator disagreement and shows standard preference models/judges poorly capture meaningful divergence. This is central to distinguishing subjectivity from noise. citeturn931594search4

Ivey, J., Gauch, S., & Jurgens, D. (2025). “NUTMEG: Separating Signal From Noise in Annotator Disagreement.” *EMNLP 2025*. Bayesian disagreement modeling; preserves systematic perspectives while filtering noise. It is multi-annotator and not temporally personalized, but conceptually close to the signal/noise distinction. citeturn819669search4

**Educational assessment and rubric sources.** Dzikovska, M. et al. (2013). “SemEval-2013 Task 7: The Joint Student Response Analysis and 8th Recognizing Textual Entailment Challenge.” *SemEval 2013*, ACL Anthology S13-2045. Primary benchmark source for SciEntsBank/student response analysis and facet-level evaluation. citeturn496477search6

Hashemi, H., Eisner, J., Rosset, C., Van Durme, B., & Kedzie, C. (2024). “LLM-Rubric: A Multidimensional, Calibrated Approach to Automated Evaluation of Natural Language Texts.” *ACL 2024*. DOI: 10.18653/v1/2024.acl-long.745. Empirical evidence for multidimensional criterion scoring and judge-specific calibration; does not learn changing natural-language standards. citeturn450384search8

Choi, J., Tate, T., & Warschauer, M. (2026). “Anchor is the key: Toward accessible automated essay scoring with large language model through prompting.” *Assessing Writing* 69, 101053. DOI: 10.1016/j.asw.2026.101053. Demonstrates substantial value from anchor essays and score-range coverage. It supports a strong anchor baseline but does not address dynamic standards or short-answer precedent validation. citeturn754719search7

Haque, S., Hettiachchi, D., & Beck, D. (2026). “Rubric-guided Prompting for Automatic Assessment Scoring.” *Learning @ Scale 2026*. DOI: 10.1145/3774398.3811581. Empirically shows gains for rubric decomposition with a large model but also model-size dependence and problematic rationale/rubric artifacts. This is strong evidence for separately evaluating criterion extraction. citeturn496477search0

Cong, L. et al. (2026). “Estimating LLM Grading Ability and Response Difficulty in Automatic Short Answer Grading via Item Response Theory.” *BEA 2026*, 259–271. DOI: 10.18653/v1/2026.bea-1.19. Uses IRT to expose response-level difficulty patterns hidden by aggregate scores. Recommended for the project’s difficulty-stratified evaluation. citeturn496477search1

Sun, Z. et al. (2026). “Rubric Spans are Label Representations: Joint LLM Encoding for Short Answer Scoring.” *EMNLP 2026*. Introduces RUSPAN/RUSPAN-RIM for rubric-conditioned scoring and transfer. It is a modern supervised baseline, not a model of teacher evolution. citeturn496477search2

Zhou, J. et al. (2026). “RubricBench: Aligning Model-Generated Rubrics with Human Standards.” *ACL 2026*. DOI: 10.18653/v1/2026.acl-long.1439. Shows a sizable gap between model-generated and expert atomic rubrics on difficult cases. It cautions against treating automatically induced personal rules as inherently valid. citeturn450384search9

**Noise, drift, and consistency.** Frenay, B., & Verleysen, M. (2014). “Classification in the Presence of Label Noise: A Survey.” *IEEE TNNLS* 25(5):845–869. DOI: 10.1109/TNNLS.2013.2292894. Foundational taxonomy of noisy-label assumptions; useful context but mostly stationary and dataset-scale rather than interactive. fileciteturn0file0

Altamirano, M., Briol, F.-X., & Knoblauch, J. (2023). “Robust and Scalable Bayesian Online Changepoint Detection.” *ICML 2023*, PMLR 202:642–663. Robust Bayesian online change detection; suitable residual-based C2 baseline but cannot itself attach normative meaning to a detected change. fileciteturn0file0

Prinster, D., Han, X., Liu, A., & Saria, S. (2025). “WATCH: Adaptive Monitoring for AI Deployments via Weighted-Conformal Martingales.” *ICML 2025*, PMLR 267:49830–49859. Provides online false-alarm-aware monitoring and limited diagnosis of types of distribution change. Particularly valuable because warning burden is a core project metric. citeturn790076search3

Benavoli, A., & Azzimonti, D. (2024). “Linearly Constrained Gaussian Processes are SkewGPs: application to Monotonic Preference Learning and Desirability.” *UAI 2024*, PMLR 244:333–348. Formal and empirical treatment of monotonic preference constraints. It gives mathematical grounding for using dominance as evidence, while also highlighting that monotonicity must be an explicit assumption. citeturn450384search0

Fageot, J., Blanchard, P., Bareilles, G., & Hoang, L.-N. (2025). “Generalizing while preserving monotonicity in comparison-based preference learning models.” *NeurIPS 2025*. Shows that generalization and monotonic response to preference observations do not automatically coincide. Highly relevant to the project’s “do not generalize every correction indiscriminately” motivation. citeturn450384search2

Ljapunov, A., Kiehne, N., & Balke, W.-T. (2026). “Deriving Necessary Validity Requirements for Evaluating the Consistency of LLM Responses.” *EMNLP 2026*. Survey of 85 peer-reviewed consistency studies; argues that valid consistency measurement must disentangle correctness, uncertainty, and generation constraints. It should temper strong claims based solely on repeated-sample agreement. citeturn450384search4

**Human-AI teaming and selective automation.** Bansal, G. et al. (2021). “Does the Whole Exceed its Parts? The Effect of AI Explanations on Complementary Team Performance.” *CHI 2021*. DOI: 10.1145/3411764.3445717. Establishes the importance of complementary team performance rather than model accuracy alone; a suitable conceptual source for K3/team-performance evaluation. fileciteturn0file0

Parcalabescu, L., & Frank, A. (2024). “On Measuring Faithfulness or Self-consistency of Natural Language Explanations.” *ACL 2024*. DOI: 10.18653/v1/2024.acl-long.329. Shows why explanation consistency is not equivalent to causal faithfulness. Relevant limitation for grading rationales and evidence traces. citeturn308373search10

Chuang, Y.-N. et al. (2026). “FaithLM: Towards Faithful Explanations for Large Language Models.” *EACL 2026*. Introduces intervention-based explanation-faithfulness tests and improvement methods. Potential follow-on method for validating explanation/evidence components. citeturn308373search9

Bai, T., & Jin, Y. (2026). “Conformal Selective Prediction with General Risk Control.” arXiv:2603.24704. Introduces SCoRE for finite-sample risk control among predictions selected for trust. Highly relevant to the proposed future automation stage, not necessary for the 500-hour core. citeturn738535academia8

Wang, Z. et al. (2026). “LEC: Linear Expectation Constraints for Selection-Conditioned Risk Control in Selective Prediction and Routing Systems.” *ICML 2026*, PMLR 306:124814–124840. Controls error probability conditional on selection under exchangeability and extends to routing. This is arguably closer than generic conformal prediction to the envisioned “automate safe cases, defer others” system. citeturn308373search6

**Governance sources.** European Parliament and Council. Regulation (EU) 2024/1689, especially Annex III and Article 14, as amended by Regulation (EU) 2026/1744. Educational systems evaluating learning outcomes remain high-risk; relevant Annex III high-risk obligations now apply from 2 December 2027. This is law, not empirical research. citeturn605183search1turn295409search1

Swiss Federal Council / OFCOM. Switzerland’s current strategy is to implement the Council of Europe AI Convention through targeted legislation plus sector-specific and non-binding measures; Switzerland signed the Convention in March 2025, and by October 2026 a consultation on binding measures was scheduled for spring 2027. These sources justify the Swiss governance relevance but do not imply that the proposed algorithm itself satisfies future regulatory requirements. citeturn295409search8turn295409search6

The resulting publication position is strongest if stated conservatively: **the project is not the first to personalize LLMs, infer rubrics, optimize prompts, estimate unreliable labels, or detect drift. Its prospective contribution is an experimentally controlled framework for deciding, interactively and transparently, when one fallible person’s feedback should alter a learned personal standard and when it should instead trigger review, with versioned precedent providing the evidence and the human retaining final authority.** That contribution is both narrower and more defensible than a broad claim to “learning from a fallible human,” and it aligns closely with what the proposed benchmark can actually establish. fileciteturn0file0