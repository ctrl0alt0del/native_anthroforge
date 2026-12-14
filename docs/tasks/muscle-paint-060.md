# Muscle Paint for 0.6.0

Work started 14 December 2026 on `codex/muscle-paint-060` from published 0.5.4
(`49851eef`). The [specification](../specification_muscle_paint.md) and the accepted
implementation plan cover one guide layer per painting, editable open geodesic
Fibers, explicit branch junctions and separate Tissue creation.

The manual budget counts all distinct Fibers across the Membrane. Auto and exact
placement use sampled shape and axial direction errors, scaled by each tolerance.
Protect shared construction. On Update, remove only unused generated Fibers
without surviving users. The entire change belongs to one undo step.

## Implementation checkpoint

The shared commands, draft history, brush, fit, branch layout, publication,
desktop panel and drawing overlay are on this task branch. The initial native
test guide and desktop mouse replay exercise the complete workflow. A ridge
test exposed alternating incident normals at the crest. Probing both sides
stabilized width and allowed a third rail to recover the crest.

The default test run stopped after 18 failures. All 18 also fail on the
unmodified application at the starting commit. The default box fixture can
fail the solver's iso-features stage. A separate real guide build succeeded
with 1,602 root vertices. Check that workflow end to end, review fit quality,
run focused regressions and finish documentation before release. Published
main still supplies version 0.5.4 to Branch Builds. Preserve its installation.
