# Muscle Paint on guide layers

- Task branch `codex/muscle-paint-guides`, integration branch `main`
- Starting revision `8373671b` (0.5.3)
- Documentation complete, ready for integration · 12 December 2026 · Europe/Bucharest · desktop

## Outcome and decisions

Update the [Muscle Paint specification](../specification_muscle_paint.md) for the released
construction model. The author chose one guide layer, following its shape across bone
gaps and adjusting local height with Fiber clearance. Keep this a specification review.
Product implementation, numerical qualification and release assignment are outside scope.

## Current state and verification

Reconciled the [guide Fiber contract](fiber-guide-attachments.md), [graph SCP restrictions](../specification_052.md)
and [guide layers](../skin_workflow.md) with the source and test definitions at
`8373671b`. The draft uses the painted guide region for the existing invalidation
rules. A generated loft remains independent of the temporary painting. The current
closed-boundary tool still creates a patch and Tissue together.

Updated the roadmap, research applicability, recommendations and proposed torso
walkthrough. Corrected the recommendations index link to its historical deferrals.
Reviewed the diff and checked relative Markdown targets and fragments on Windows
with MarkdownIt, including the acceptance link from the torso audit.
`git diff --check 8373671b` passed. This review used a single writer following
the project instruction. No application, GUI or packaging tests were needed.

## Next action

Integrate the documentation into `main`. Future implementation must qualify the
actual loft across guide curvature and branch seams, along with transient undo
and stale publication. No external assets are needed for this review.
