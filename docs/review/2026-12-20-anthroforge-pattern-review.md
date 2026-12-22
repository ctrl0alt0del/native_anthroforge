# Design review of the Membrane inflation base

## Project summary

| Field | Value |
| --- | --- |
| Project | AnthroForge |
| Languages | Python, QML, JavaScript and native geometry bindings |
| Mode | Design document review with a focused integration check |
| Scope | [Membrane inflation base specification](../specification_membrane_inflation_base.md), [criteria](../tasks/guide-support-criteria.md) and experiment record (study 1) |
| Baseline | Source paths below are relative to `src/anthroforge` at inspected local main `9e3ea484`. The research branch predates several components. |

**Assessment.** The design is suitable for a staged prototype. The first
release risk is losing the material domain when fill changes connectivity.
Replaying the stored vectors and the older lift controls tests the representation. It says
little about whether the selected surface is anatomically appropriate or
free of intersections. This review covers the proposed change only.

## Patterns currently in use

| Pattern | Category | Location | Assessment |
| --- | --- | --- | --- |
| Command | Behavioral | `desktop/qml/ChainDialog.qml:130` and `application/guide_chain_operations.py:121` | Keep one application transaction. The membrane draft must not call the command that edits an SCP batch. |
| Adapter | Structural | `application/mesh_fit/review.py:21–27,90` | Import already prepares and installs through ordinary guide painting. Extend the same inputs. |
| Strategy | Behavioral | `application/membrane_strategies.py:43` and `application/membrane_placement.py:20` | Existing height laws and panel placement have separate responsibilities. A new height law cannot supply missing guide geometry. |

## Recommended patterns

| Opportunity | Pattern | Where | Impact | Priority |
| --- | --- | --- | --- | --- |
| Resolve original and filled supports consistently | Adapter | Preparation, material queries and guide composition | High | High |
| Vary support inputs without duplicating fill and acceptance | Strategy | Chain and group geometry preparation | High | High |
| Keep solver and provisional geometry outside authored state | Dependency injection | Existing builder registry and worker boundary | Medium | Medium |

### Resolve one generation of support

Introduce one application operation that resolves an input revision and
optional fill recipe to a read-only surface, generation, material identity
and contributor mapping. Adapt the existing checkpoint query for the
unchanged case. Pass the result to all consumers in the operation.
The extra retained surface costs memory. In exchange, clipping, handles,
directions, rest and guide publication can agree about the same face.

In `application/guide_paint.py:125–138` and
`application/membrane_geometry.py:89–99` preview and reevaluation currently
apply an offset on a clipped patch. Resolve either procedural lift or an
explicit displacement field and add the total vector exactly once. Keep
one authority for placement. A fitted vector field is valid authored
material when bound to the footprint. A separately indexed reference mesh
cannot substitute for that binding. Audit `application/membrane_boundary.py:68–113`,
`application/membrane_pins.py:46–55`, `application/membrane_field.py:36–43`,
`application/membrane_preparation.py:110–115` and
`application/guide_contributions.py:45–55,108–122` together. One missed
lookup could place an edit onto an unrelated part of the old guide.
Test BASE-1 to BASE-4 and FIT-1.

### Preserve the hand strategy

`core/guide_chains.py:33–49` enforces individual same-batch hulls and
parent-to-child paths. Keep those checks. A group reads existing physical
contributors without editing their batch. Each strategy produces owned
point sets with source identities. Share the ordering, enabled gaps,
section validation and union stages. `avbd_runtime/chain_bridges.py:32`
and `avbd_runtime/batch_enclosure.py:181` are the hand baseline. Reuse
their geometry where the contracts match. Verify FILL-1 and FILL-2.
A single row type with optional parent, optional members and an optional
extent would permit contradictory settings. Keep distinct validated inputs.

### Keep the worker replaceable

At the existing builder registration boundary, provide a callable that
takes evaluated snapshots, physical instance IDs, enabled connections,
cuts, sections and cancellation. It returns the support and provenance
or an explicit error. Keep numerical ownership with the geometry worker.
An in-memory test adapter should return either an unchanged support, a
same-count reordered support, or a delayed failure. Exercise cancellation,
stale acceptance and undo with LIFE-1. Avoid a second coordinator, service
locator or parallel cache. Test the real implementation for geometry and
cost. A fake cannot establish either.

## Dependency and layer review

| Layer | Findings from declarations and imports | Design response |
| --- | --- | --- |
| Core | `core/membranes.py` and `core/guide_chains.py` use standard library and core types. No dependency on QML or native workers was found there. | Keep field parameters and domain validation here. |
| Application | `application/membrane_geometry.py:10` imports native bindings, `application/guide_paint.py:11` imports native topology and `application/guide_contributions.py:9` imports native material adapters. | These direct dependencies limit isolated testing. Keep new support policy testable with data and callables. Restrict native access to the current geometry boundary without a repo-wide rewrite. |
| Interface adapters | The current chain dialog assembles path edits locally and submits a skeletal batch. | Reuse its interaction model. Share validation with headless commands and keep the membrane draft independent of batch edits. |
| Infrastructure | `avbd_runtime/batch_enclosure.py` constructs and audits a batch. `application/outer_guide.py:88–126` composes displacements on an existing mesh. | Keep construction separate from indexed edits. A changed material domain requires construction before replay. |

## Anti-patterns to prevent

These are design risks, not production defects reproduced during this review.

| Risk | Location | Failure | Prevention |
| --- | --- | --- | --- |
| Parallel creation path | Reconstruction | A low-error candidate survives only while a reference or hidden fitted mesh exists. | Reopen from persisted controls and score the regenerated output. |
| Implicit state flag | `application/membrane_preparation.py:43` | A clearance-only test would measure the wrong rim distance after displacement with zero clearance. | Ask whether placement changed the base geometry. Keep support distances and physical distances explicit. |

## Summary

Three useful patterns already exist. Two of the three recommendations
have high priority. The two risks have explicit regression cases in the
[acceptance table](../specification_membrane_inflation_base.md#acceptance-and-qualification).
Start with ordinary footprint parity. Keep any fill that changes topology
experimental until the material mapping and downstream audit pass.

## Machine-readable summary

~~~json
{
  "review_date": "2026-12-20",
  "mode": "design_doc",
  "languages": ["Python", "QML", "JavaScript", "C++"],
  "scope": "docs/specification_membrane_inflation_base.md",
  "patterns_in_use": [
    {"pattern":"Command","category":"behavioral","location":"ChainDialog","assessment":"well_implemented"},
    {"pattern":"Adapter","category":"structural","location":"mesh_fit.review","assessment":"well_implemented"},
    {"pattern":"Strategy","category":"behavioral","location":"membrane_strategies","assessment":"well_implemented"}
  ],
  "recommendations": [
    {"opportunity":"Resolve one effective support","pattern":"Adapter","location":"material queries","impact":"high","priority":"high"},
    {"opportunity":"Preserve chain rules","pattern":"Strategy","location":"fill preparation","impact":"high","priority":"high"},
    {"opportunity":"Test stale workers","pattern":"Dependency injection","location":"builder registry","impact":"medium","priority":"medium"}
  ],
  "anti_patterns": [
    {"anti_pattern":"Parallel creation","location":"import","issue":"Hidden fit dependency"},
    {"anti_pattern":"Implicit state flag","location":"rim distance","issue":"Clearance alone misses displacement"}
  ],
  "counts": {"patterns_in_use":3,"opportunities":3,"high_priority":2,"anti_patterns":2}
}
~~~

## Study sources at fbbccaae

The study branch retains the prototypes and supporting evidence.
Use these paths at the recorded commit.

1. `tools/experiments/inflation_base/FINDINGS.md`
