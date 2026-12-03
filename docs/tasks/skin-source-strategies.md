# Skin construction strategies

Source capabilities now choose the draft construction strategy before worker execution.
Point-based tissues supply a closed finished surface and use the existing local hull,
remesh and StVK enclosure algorithm. They remain tissues; no synthetic SCP, base surface,
collagen settings or topology budget is introduced. Surface-based tissues retain the
corresponding-base displacement algorithm. Curve-based tissues remain explicitly unsupported.

The pattern is a shared source policy plus a strategy registry. `core.skin_source_policy`
owns capabilities, eligible controls, defaults and effective Follow/Fill routing.
`application.skin_stage_policy` compiles inherited declarations, source order and limb
attachment settings into an execution plan. The AVBD adapter serializes owned geometry;
worker orchestration executes the already selected enclosure and displacement stages.
This follows the [Strategy pattern](https://refactoring.guru/design-patterns/strategy):
selection belongs to the client/policy, while the execution context delegates.

```mermaid
flowchart LR
    UI[Skin panel / Inspector] --> Commands[Shared authoring commands]
    API[Authoring API] --> Commands
    Commands --> Authored[Persisted contributor intent]
    Authored --> Policy[Source capability and inheritance policy]
    Source[Accepted geometry and source identity] --> Policy
    Policy --> Projection[Choices and effective behavior]
    Projection --> UI
    Policy --> Plan[Strategy compiler]
    Plan --> Enclosure[Geometry enclosure: Follow / Limb / Fill]
    Plan --> Displacement[Surface displacement]
    Enclosure --> Worker[Worker lifecycle and checkpoints]
    Displacement --> Worker
```

| Source capability | Default | Additional input | Authored overrides |
| --- | --- | --- | --- |
| SCP | Follow, inherited through the SCP tree | SCP geometry | Follow, Fill, child attachment limb |
| Point-based VCP | Follow geometry, independent of anchor | Finished tissue surface | Follow, Fill |
| Surface-based VCP | Surface displacement | Corresponding base and finished surface | No enclosure mode |

`INHERIT` remains the persisted value for backward compatibility. It means source default
for point VCPs and tree inheritance for SCPs. Point VCPs do not inherit limb parameters from
an anatomical anchor. Fill remains saved-but-blocked until explicit compartment inputs
exist; it never silently runs Follow. The same eligibility checks serve desktop and API.

SCP sibling order and mirror ordering remain stable. Point enclosures follow the ordinary
SCP Follow prefix and precede attachment-specific limb stages; surface displacements run
after all enclosure stages. Point order is document order, including mirror instances.
The first envelope still requires an SCP root. Developer recipes must include every
captured contributor and cannot assign SCP attachment routes to point tissues.

The numerical runtime's legacy `bones`/`muscles` recipe fields are private adapter names,
not source classifications. Each serialized step also carries the real owner, kind and
mirror instance. Public construction evidence and checkpoint phases use enclosure and
displacement terminology. Protocol/builder/checkpoint version 4 invalidates old execution
prefixes while preserving accepted geometry and allowing old projects to open. New prefix
hashes include strategy, source identity, geometry, normalization and runtime identity.
Changing a bulk volume invalidates its enclosure suffix and subsequent muscle work.
Appending muscle work reuses the complete enclosure prefix.

The change does not enable VCP-to-VCP stacking or alter either numerical algorithm,
padding, rest-length ratio, convergence criteria, remeshing or solver parallelism.

## Qualification

The real abdominal candidate was captured through the production adapter: nine torso SCP
instances, the point-based intestinal-volume proxy, then ten abdominal muscle instances.
The enclosure addition passed closedness, self-intersection, containment and degeneracy
audits; abdominal displacement retained the enclosure and completed successfully. The
muscle append restored all ten enclosure checkpoints without rerunning the skeleton.

Sequential comparison with the same runtime: nine torso enclosures took 16.000 seconds;
adding the volume took 18.117 seconds, including 2.345 seconds for the new enclosure step.
The preceding skeletal vertices and faces were byte-identical. The first cold volume run
took 23.411 seconds; these small samples do not establish a general speedup. Appending ten
abdominal muscle instances took 22.472 seconds, including worker startup and checkpoint
restoration. No full-body timing claim is made. See the
[recorded measurements](skin-source-strategies-performance.json).

![Actual accepted torso meshes, front and side at the same scale](skin-source-strategies.png)

The volume fills the waist; abdominal displacement broadens it further and leaves visible
creases. This demonstrates the processing behavior, not a finished anatomical skin design.

Selected-source regression tests cover capability-dependent input ports, point default
versus SCP inheritance, persistent overrides, undo, Fill errors, limb rejection, mirrored
identity, stage order, final-revision invalidation and compatible prefix reuse. Whole-body
shape qualification has not been performed for the new proxy.

Automated checks: 420 skin/SCP tests passed. Targeted strict type checking passed for the
14 affected source modules. The real QML controls passed point selection, mode changes
through shared commands and undo. GUI controls and numerical checks are separate evidence.
An additional developer-recipe regression verifies that a point tissue cannot replace the
required SCP root. Packaged authoring with a clean PATH passed point enclosure, extended
save/reopen, volume edits and reuse of the unchanged skeletal checkpoint. All 8,541 files
listed by the bundled numerical-runtime manifest passed size and SHA-256 verification.

Qualification artifacts are disposable under the main project's
`build/avbd-model-preferences-20261129/skin-source-strategies/`. The accepted comparison image
is retained alongside the delivery evidence; an anatomical proxy remains user-authored
geometry and its dimensions are not an anatomical correctness claim.
