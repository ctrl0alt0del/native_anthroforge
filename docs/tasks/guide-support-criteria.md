# Guide support criteria

Use **C1–C4** and **A1–A5** to decide whether representing an underlying
structure improves a [guided VCP](guiding-surface-vcps.md) enough to justify
its cost. Compare alternatives at the same required level of shape quality.

The anatomical support study (study 1) applies
these criteria to the supplied projects and proposes reusable representations.
Its worked examples (study 2),
reconciliation rules (study 3) and
measured costs (study 4) are design
evidence. The criteria below remain the basis for evaluating an application change.

## Agreed direction

Design for any species whose anatomy can be decomposed into structures.
**Automate recurring patterns and let authors handle individual
cases.** A pattern describes a family of geometric relationships that can
recur across species. The author can identify where it applies, supply the
missing information, correct the result or author an exceptional case directly.
The design must accommodate anatomy outside any predefined catalog.

For example, a pattern might span a row of adjacent structures to support an
overlying sheet. An author could select the row once and correct an unusual
gap locally. Ribs are one possible instance. The pattern, controls and storage
model in this example remain open.

First choose the appropriate checkpoint. A VCP that passes beneath a later
bone can use a checkpoint before that bone enters the guide. Then assess
whether missing support still changes the result. A gap alone cannot tell us
which tissue is missing or whether it needs its own entity. A bursa is one
candidate to evaluate. No separate bursa object or fluid simulation is assumed.

## Computational criteria

**Customization has the tighter budget.** Preserve the existing rules for
choosing between the two workflows.

- **Construction** adds, removes or restructures entities. It can spend more
  time finding correspondences and fitting geometry, within a reasonable wait
  for the author. A change to topology or indexing can require reconstruction.
- **Customization** changes parameters of existing entities while preserving
  their attachment domains. Preserve responsiveness or add only a small
  fraction of the existing update time. Aim to evaluate VCP displacement in
  one deterministic pass using the relationships established at construction.

Each accepted checkpoint must remain valid. A speedup that skips required
checks or introduces intersections fails C4.

| ID | Criterion | What to compare |
| --- | --- | --- |
| **C1** | Customization overhead | Change pelvis angle or rib cage volume while preserving topology. Measure from the edit to the accepted guide with all affected checkpoints updated. Include all support instances in the model. |
| **C2** | Construction overhead | Add or remove one structure. Measure the wait for the affected checkpoint and for all later checkpoints to finish. Also measure a complete build with every instance present. |
| **C3** | Reuse | Identify what construction establishes once, what each edit reevaluates and what invalidates the saved relationships. Count unexpected rebuilds during customization. |
| **C4** | Stability | Check correspondence, folds, self-intersections and repeatability through successive edits and a return to the starting parameters. Include validation and recovery in the timings. Record failures separately. |

For C1, compare the same edit on the same hardware and project with and
without the proposed support. Report both absolute times and
`100 × (candidate time − baseline time) / baseline time`. Report preview
latency separately. The [guide experiment protocol](guided-surface-update-optimization.md#3-shared-experiment-protocol)
describes the measurement stages.

**Proposed discussion ranges for C1 only.** Below 5% would be excellent,
5–15% acceptable, above 15% through 30% would need justification, and above
30% would prompt reconsideration. These ranges are unapproved and unmeasured.
The acceptable construction wait is also open.

## Authoring criteria

Evaluate **authoring from scratch** and **reconstruction from supplied
geometry** separately. For each, compare the first instance, reuse of the same
pattern and an exception. Include the work needed to find data, correct the
result and keep it usable after later edits.

| ID | Criterion | What to compare |
| --- | --- | --- |
| **A1** | Data availability | Which reference meshes or annotations must the author obtain? Can they finish if the underlying structure has no separate mesh? |
| **A2** | Required decisions | Count independent selections, boundaries, handles and parameter choices. Separate setup shared by the family from work repeated per instance. |
| **A3** | Required expertise | Record which decisions require anatomical knowledge, geometric modeling skill or numerical tuning. |
| **A4** | Correction effort | Record time and edits to reach an acceptable shape, including retries and abandoned attempts. Can a local exception be fixed without rebuilding the whole pattern? |
| **A5** | Maintenance | After an underlying parameter changes, count supports and dependent VCPs that need manual repair. Check whether individual corrections survive. |

The SCP import workflow illustrates A1 and A2. A supplied bone mesh can replace
an open-ended sequence of primitive and deformer edits with a bounded import
workflow. That benefit depends on obtaining the mesh. Keep these observations
separate so a low click count cannot hide costly data preparation or repair.

## How to compare a proposed pattern

Start with the same checkpoint and target shape. Compare omitting the support,
using the pattern and authoring the case individually. Record the following
alongside the criterion IDs.

1. **Benefit.** Which visible or measurable shape error does the support fix?
   For reconstruction, evaluate the complete reinflated shape against the
   supplied mesh. An approximate deep surface is acceptable if the result
   reproduces the target. Thickness alone cannot establish placement.
2. **Cost.** Report C1–C4 for the complete model and A1–A5 for both workflows.
   Mark untested cases explicitly. Keep shape quality and effort visible
   separately.
3. **Decision.** State when to use the pattern, when an author should take
   over and what evidence is still missing. Whether support belongs in a
   separate entity, a shared guide operation or the consuming VCP remains open.

## Study sources at fbbccaae

The study branch retains the prototypes and supporting evidence.
Use these paths at the recorded commit.

1. `docs/research/guide_support/README.md`
2. `docs/research/guide_support/entities.md`
3. `docs/research/guide_support/reconciliation.md`
4. `docs/research/guide_support/measurements.md`
