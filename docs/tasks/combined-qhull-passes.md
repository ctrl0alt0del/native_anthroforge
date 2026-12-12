# Combined Qhull passes for guide building

- Task branch `codex/combined-qhull-passes` from `main` at `41a5e045`
- Specification and review complete on 2026-12-12, Europe/Bucharest, desktop

## Outcome

[Proposed specification](../specification_combined_qhull_passes.md) for one
layer 0 extension over a set of sibling SCPs. The author confirmed that
adding a member regenerates the whole pass checkpoint and every generated
mirror joins the same hull. [Architecture index](../architecture.md).
Documentation only.

## Design review

Repository-backed review at the starting revision. Direct work per project
instructions. The requirements, failure and evidence reviews ran sequentially.
The IDs below refer to the local refinement report. The specification gives
the recommended behavior, scenarios and checks.

| ID | Topic | Review type | Priority | Owner | Decision or check |
| --- | --- | --- | --- | --- | --- |
| Q-005 | Recovery | Regression | Blocking | Engineering | Resume only at a complete step and retain earlier siblings (E-005, E-006, E-014). |
| Q-006 | Physical ancestry | Investigation | Blocking | Geometry engineering | Trace bridge face ownership through remeshing (E-004, E-007, E-011). |
| Q-001 | Membership | Decision | Design | Product | Propose a single assignment with atomic moves (E-001, E-002). |
| Q-002 | Eligibility | Decision | Design | Product | Propose matching Follow settings and density (E-002–E-004). |
| Q-003 | Structural editing | Regression | Design | Engineering | Recheck promotion during selection and undo (E-001, E-010). |
| Q-004 | Group parent | Investigation | Design | Geometry engineering | Qualify a cold start without a physical ancestor separately (E-002, E-004, E-012). |
| Q-007 | Publication | Regression | Design | QA | Protect pending edits and reject stale results (E-008, E-009, E-013). |
| Q-008 | Storage | Regression | Design | QA | Round-trip authoring and durable boundaries in the appropriate formats (E-005, E-006, E-013). |

Evidence by ID, in order within each row

| IDs | Inspected locations |
| --- | --- |
| E-001–E-004 | User requirement, `skin_tree.preorder`, `skin_stage_policy.skeletal_sources` and `compile_step`, `skin_avbd_capture.stage` and `enclosure_steps` |
| E-005–E-008 | `enclosures.complete/restore/checkpoint`, `skin_avbd_checkpoints.prepare/bundle`, `guide_correspondence.sources/compatible`, `skin_jobs.publish/install` |
| E-009–E-012 | [Applied configuration test](../../tests/test_skin_builder_configuration.py), `deletion.promoted_entities`, `joint_enclosure.prepare_pair/solve`, [batching study](scp-guide-batching.md) |
| E-013–E-014 | `skin_checkpoint_storage.project`, [prefix invalidation test](../../tests/test_skin_avbd_checkpoints.py) |

## Verification and next actions

The refinement validator checked 8 findings, 14 evidence entries and 7
dependencies. Reviewed the diff and checked relative links and both external
references. A standalone Python 3.12 check reproduced the K0–K5 trace,
earliest invalidation, nonadjacent and nested examples. SciPy 1.15.3
enclosed 40 and 56 synthetic cube vertices in one call per input set.
No app tests, desktop inspection or packaging run for this documentation
change. Merge to main and verify the published revision.

For future implementation, characterize the ordinary path and prototype
the shared patch on a warm checkpoint. The packaged 0.5.2 runtime was
inspected read-only. Native face lineage and the result on user-provided
rib geometry still need an implementation and qualification. No local
assets are needed to review this proposal.
