# Claude handoff for the question-generation pilot

Review the state at `ced429c`. The [committed protocol](PLAN.md), [original outputs](full/results.json), [source excerpts](sources.v1.json), [ASPIRE receipt](aspire.checked.json), and [replay instructions](README.md) are available. The manuscript and AIR outreach draft are on this same experimental branch. [Manuscript](../../../../paper/MANUSCRIPT_DRAFT.md) · [AIR follow-up](../../../../docs/air-discussion/FOLLOW_UP.md)

## Model choice and what the run establishes

Qwen2.5 0.5B Instruct was already available in the cloud and made the local harness runnable. The 1.5B transfer timed out and the partial file failed verification. The matched generation results therefore describe the small-model pilot. They give no comparison with a capable contemporary model. All nine responses are retained, including four JSON failures. Two stopped at the token cap. PDF extraction also introduced literal control characters into some evidence and generated strings. A response can contain a useful idea even if it fails to parse.

## Unblinded check of all nine questions

I read each response against the two method excerpts. I checked whether it used both sources, specified what would change and identified an interpretable comparator and outcome. This is an author-side diagnostic. It is separate from the independent review and contains the arm identities. Give reviewers only the [blinded packet](full/review-packet.json).

| ID | Pair | Representation | Question-level check |
|---|---|---|---|
| Q01 | BOHB → MSDNet | Quote | Asks about the budget distribution, mixes anytime and batch objectives, and gives no BOHB intervention. |
| Q02 | Adam → DMD | Atom | Asks about Adam's gradient moments and leaves out DMD. |
| Q03 | Adam → DMD | Raw | Names both methods. Missing a definition of the gradient or state statistic being updated in the DMD estimator. The norm of the operator alone does not measure initialization bias. |
| Q04 | DMD → BOHB | Atom | Truncated. Asks for DMD under several budgets without specifying a BOHB operation, policy or competing configuration. |
| Q05 | DMD → BOHB | Raw | Asks how BOHB differs from Hyperband, then repeats the question across all four fields. No DMD transfer. |
| Q06 | DMD → BOHB | Quote | Asks how budget affects configuration evaluations. Gives no DMD role and introduces a uniform budget distribution without evidence. The saved output contains an invalid JSON control character. |
| Q07 | Adam → DMD | Quote | Asks about gradient estimate bias and decay rates. DMD is absent and the comparison is underspecified. |
| Q08 | BOHB → MSDNet | Raw | Describes how BOHB already selects configurations. No budgeted classification intervention is defined. The saved output contains an invalid JSON control character. |
| Q09 | BOHB → MSDNet | Atom | Truncated, yet contains the clearest transfer seed. Suggests Hyperband for batch prediction, without specifying the policy to tune, a matched tuning budget or a comparable cost measure. |

**Worked revision of Q09.** At a fixed tuning budget and matched average inference FLOPs, does successive halving over calibration subsets select early-exit thresholds with lower held-out classification error than random search over the same threshold space? Keep the trained classifier fixed. Include a fixed threshold and report how well small-subset rankings carry over to the largest subset. I supplied these details after the run. The candidate remains unexecuted and its exact novelty is uncertain. [Test design and prior-art leads](PRIOR_ART.md)

## Review sequence

1. Check Q09 and Q03 against their full source sections. Separate a transferable operation from a shared term. Keep unexplained but testable ideas eligible.
2. Replay the code on the pinned sources and preserve the original receipts. For a new run, normalize PDF control characters with recoverable source offsets. Keep malformed outputs and assess answer validity separately from parsing.
3. Freeze a fresh set of questions and one stronger shared generator before scoring. Hold source pairs and caps fixed across raw excerpts, quotes and standalone atoms. Score source faithfulness and testability with independently blinded readers. The original review packet remains ready for an independent scorer.
4. Keep the two evaluation threads distinct. Claude's [learning-test PR #3](https://github.com/rishab2114/cross-engine/pull/3) tests whether a ranker predicts later co-tagged pairs. Test 1 missed its matched-popularity criterion. Test 2 was frozen at `79de2a0` with no run recorded in the version checked. This pilot tests whether the evidence representation helps a model formulate a useful question from a fixed pair. Neither score substitutes for the other.

The registered 40-question result stays in [Claude's short report](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/paper/SHORT_REPORT.md). Its [100-item human review packet](https://github.com/rishab2114/cross-engine/tree/461ee05c3f3c6ebd958b325241cd7118b09c93f3/experiments/human_check) is a different assessment of disputed historical matches.
