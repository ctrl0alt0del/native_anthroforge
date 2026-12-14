# Muscle Paint for 0.6.0

Implemented on 14 December 2026 in `codex/muscle-paint-060` from published
0.5.4 (`49851eef`). The [specification](../specification_muscle_paint.md)
covers painting on one guide layer, editable open geodesic Fibers, explicit
branch junctions and separate Tissue creation. Desktop and
[headless authoring](../authoring_api.md#muscle-paint-in-060) share the
operations. Drafts live in session history. Saved construction survives reopening.

The manual count includes all distinct main and branch Fibers. Auto and exact
placement minimize the larger sampled error relative to its own tolerance.
Update retains the Membrane identity. It checks the chosen layout for changes
to shared Fibers before publication. A private trial may move a rail that ends
up unchanged. A five-Fiber regression covers this case. Only unused generated
Fibers without other users are removed, in the same undo step.

## Verification from source

- The focused run passed 78 tests, including 37 [Muscle Paint tests](../../tests/test_muscle_paint.py).
  The other suites cover guide Fiber authoring and transport, native branches,
  guided paths, surface history, path collisions and skin jobs.
- On the controlled ridge, two rails missed the crest by over 30 mm. Auto
  added a third to meet 9 mm. Separate tests cover reversed stroke travel,
  perpendicular flow, invalid branches, cancellation and stale publication.
  See [CH-108](../computation_history.md#ch-108--muscle-paint-on-a-single-guide-060-development-14-december-2026)
  for the sampling limits and the raised-layer projection fix.
- The [desktop replay](../../tools/muscle_paint_acceptance.py) used actual
  pointer events and the installed native solver. It painted a crossing,
  picked one of two highlighted roots and undid the choice and stroke
  separately. Generate selected a four-Fiber Membrane. Update reduced it to three. Create Tissue ended the
  draft and the next guide became current. The replay reported no QML warnings.
- The [headless example](../../examples/muscle_paint.json) kept the same
  Membrane ID. Sampled errors were 1.261 mm and 1.085° at four Fibers, then
  1.623 mm and 1.085° at three, within the example's 2 mm and 10° limits.
  Another solver run generated a second Membrane on the resulting layer 1.
- Broader checks remain red. The default run stopped after 18 failures.
  A separate regression run had 5 failures and 21 setup errors. Both sets
  reproduced on the baseline. Most cases lack a current guide. The default
  box can fail during iso-feature generation. The other cases include a
  source-motion assertion and existing long functions. The changed Python
  and QML files pass the 15-line check. Ruff found no new violations.
  In a separate run, 65 painting, guide and
  mirror tests passed with the controlled guide fixture.

## Measurements and remaining release work

One coordinator trace used the bundled box graph with 1,602 root vertices.
The worker column includes projection, fitting and validation as applicable.
These observations do not establish performance on anatomical projects.

| Operation | Prepare (ms) | Worker (ms) | Publish (ms) | Path assets held |
| --- | ---: | ---: | ---: | ---: |
| Paint one stroke | 0.070 | 6.516 | 0.227 | 0 |
| Generate four Fibers | 0.110 | 190.957 | 0.987 | 4 |
| Update to three | 0.082 | 45.400 | 1.285 | 4 including undo |

Exercise the remaining [acceptance cases](../specification_muscle_paint.md#10-research-and-implementation-acceptance)
on representative geometry, including mirrored rib gaps, folds, narrow occlusion,
closely spaced roots and curved branch seams. Profile projection, fitting and
validation individually before confirming the provisional 1 mm and 10° defaults.
Resolve the baseline failures and repeat the full suite.

[Branch Builds](../release_candidate.md) still derives 0.5.4 from published
main. Neither Quick nor Full ran. After integration and publication of the
0.6.0 tag, verify the portable installation, matching source archive and
packaged replays. Preserve earlier versions.
