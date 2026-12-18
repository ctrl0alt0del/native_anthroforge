# AnthroForge · RigidRBF design pattern review

**Recommendation** — Put the guide conciliator in the existing skin planning path. Give it a pure decision per checkpoint and a single explicit way to request Full rebuild. Keep numerical proposals, accepted results and solver restart state separate. [Implementation design and test sequence](rigidrbf-implementation.md)

## Project summary

| Field | Value |
|---|---|
| Languages | Python 3.12, QML, C++ |
| Mode | Design document review with focused source checks |
| Scope | RigidRBF guide editing, migration, publication and affected callers on local main `9e3ea484` |
| Design reviewed | Supplied RigidRBF Draft 0.2 with interview decisions Q1–Q14 and final Full rebuild clarification, [architecture](../architecture.md), [pipeline](../specification_skin_pipeline.md), [guide workflow](../skin_workflow.md), [Calculate Bones](../tasks/shortcut-fit-release.md) |
| Evidence limits | Static review of the named paths and prototype evidence plus a local numerical library probe. The external draft was reviewed in sections during refinement. No integrated implementation or runtime qualification. |

## Patterns currently in use

| Pattern | Category | Location | Assessment |
|---|---|---|---|
| Layered architecture | Architectural | [core/skin_pipeline.py](../../src/anthroforge/core/skin_pipeline.py) and [application/skin_pipeline.py](../../src/anthroforge/application/skin_pipeline.py) | Good separation of desired work from its execution. Follow this precedent. |
| Command | Behavioral | [command_sets/skin.py](../../src/anthroforge/application/command_sets/skin.py) lines 47–48, 67 | Shared user operations. A programmatic caller can currently request the same build as a user. |
| Strategy | Behavioral | [skin_stages.py](../../src/anthroforge/application/skin_stages.py) and [skin_builder_registry.py](../../src/anthroforge/application/skin_builder_registry.py) | Existing registration fits actual construction strategies. RigidRBF operates on accepted geometry and belongs in transport. |
| Adapter | Structural | [guide_contact_surfaces.py](../../src/anthroforge/application/guide_contact_surfaces.py) and [guide_attachment_audit.py](../../src/anthroforge/application/guide_attachment_audit.py) | Stable physical ordering and separate raw and physical checks. The exception-only rejection path needs a structured outcome for correction. |
| Dependency injection | Modern | [context_services.py](../../src/anthroforge/application/context_services.py) lines 13–28 | Composition already exists per editing context. Use it for the guide executor and cache lifetime. |

## Recommended patterns

| Opportunity | Suggested pattern | Location | Impact | Priority |
|---|---|---|---|---|
| Make the requested action and target explicit | Command | Guide intent and caller adapters | High | High |
| Select a transfer per checkpoint | Strategy | Guide conciliator and existing transport dispatch | High | High |
| Isolate a numerical proposal and its independent audit | Ports and adapters | Guide worker and portable geometry | High | High |
| Share result packaging across solvers | Adapter | Guide publication | Medium | Medium |

## Detailed recommendations

### 1. Command · Keep user authority with the request

Automatic scheduling and authorization are distinct. Capture a typed purpose and concrete target with the job. Let only a direct user build action request Full rebuild. Pass the purpose through retries, remapping, candidate checks and deferred execution. This adds one explicit input but removes the need to infer intent from job names. Test an ordinary refresh and a direct Rebuild against the same stale checkpoint.

### 2. Strategy · Use small functions for the real variants

The draft allows live legacy rows and newly migrated rows in one sequence. Select the operation once per target from captured facts. Keep a short exhaustive decision table, then invoke the selected callable. Let the legacy function retain Kinetic and Harmonic behavior. A rejected RigidRBF candidate ends private work. Avoid a chain of fallback handlers, a new builder plugin and a subclass per route.

### 3. Ports and adapters · Keep the solver replaceable

The guide operation needs positions and independently verified contact outcomes. Give it small callable contracts for proposal and audit. The production adapter maps captured arrays and invokes the portable solver and existing auditor. Tests pass a deterministic candidate or a specified rejection. The contract costs a few records and makes cancellation, units and identity testable without Qt or a native process. Keep storage and retry decisions out of the numerical package.

### 4. Adapter · Remove the publishing dependency on a particular solver

[guide_attachment_transport.py](../../src/anthroforge/application/guide_attachment_transport.py) lines 182–211 read a facade's cancellation, frame and current colliders. Extract a value carrying only the matched frame and latest collider positions. Pass cancellation explicitly. Preserve `ComputedStage`, original binding, construction generation, material data and live scene binding. Test that the coordinates transformed by the recorded frame match the captured scene. Avoid a fake Kinetic facade around RigidRBF.

## Clean Architecture review

**Overall assessment — targeted boundary changes needed.** Apply [the dependency rule](https://www.informit.com/articles/article.aspx?p=2832399) at the new boundaries. These findings describe extension risks in the present implementation.

| Layer | Assessment and evidence | Implementation rule |
|---|---|---|
| Domain | Good. An import scan of `core/guiding_surface.py`, `core/guide_construction.py` and `core/skin_pipeline.py` found no native, UI or application dependencies. | Keep the new decision pure. Domain facts describe a guide, its prerequisites and a request. |
| Use cases | Needs improvement. [skin_job_intents.py](../../src/anthroforge/application/skin_job_intents.py) lines 42–49 import route policy from [guide_attachment_transport.py](../../src/anthroforge/application/guide_attachment_transport.py), which binds to native implementations at lines 10–15 and 185. [candidate_guides.py](../../src/anthroforge/application/candidate_guides.py) lines 39–49 uses this path separately. | Move route selection inward. Both callers use the same application operation. Native imports remain at the worker boundary. |
| Interface adapters | Needs improvement. [muscle_paint_entry.py](../../src/anthroforge/desktop/muscle_paint_entry.py) lines 22–36 turn tool entry into a build. [guide_layers.py](../../src/anthroforge/application/guide_layers.py) lines 175–185 collapse the selected skeletal target into a generic stage. | Request readiness from the application. Carry target identity into the explicit operation. Render status without scheduling work. |
| Infrastructure | Reusable. [skin_jobs.py](../../src/anthroforge/application/skin_jobs.py) line 14 imports native cancellation. The [native auditor](../../native/attachment_math/skeletal_audit.cpp) already evaluates both groups. | Keep dispatch and process integration at this edge. The pure policy receives outcomes. No need to rework unrelated native clients. |

## Anti-patterns observed

### Kent Beck style review

**Overall code health — good reusable mechanisms with three risks for this change.** Use a [test-first sequence](https://martinfowler.com/bliki/TestDrivenDevelopment.html) and separate behavior-preserving extractions from new behavior.

| Anti-pattern | Location | Issue | Recommended alternative |
|---|---|---|---|
| Implicit default action | [skin_jobs.py](../../src/anthroforge/application/skin_jobs.py) lines 135–142 | An unfamiliar skeletal operation can reach the ordinary builder through the final branch. | Reject unknown actions. Require a positive build decision and test zero calls on failure. |
| Duplicated dispatch | [candidate_guides.py](../../src/anthroforge/application/candidate_guides.py) lines 39–49 and [skin_job_intents.py](../../src/anthroforge/application/skin_job_intents.py) lines 39–50 | Private and live paths can disagree about eligibility. | Extract the common decision before adding the new path. Keep publication private where appropriate. |
| Hidden dependency | [guide_pose.py](../../src/anthroforge/application/guide_pose.py) lines 12–26 and 37–48 | One method is passed across the sequence. A later enclosure could be visited before changed tissue is settled. | Use per-row eligibility and stop at the first unresolved dependency. |

**High priority** — Prove the user-only build rule and per-checkpoint migration with spies before integrating numerical code. **Medium priority** — Extract solver-neutral output packaging with a characterization test for the existing fit-only optimization. **Defer** — New worker processes or extra caching until profiles justify them. Keep immutable assets, command history, per-context services and the tested scheduler. Avoid a new event bus, generic repository, dependency container or general-purpose state machine.

## Summary

Five patterns are already useful. Four targeted changes address three observed risks. Three changes are high priority. The first test should show that an invalid Fast result preserves the accepted checkpoint and invokes neither the legacy solver nor Full rebuild.

## Machine-parsable summary

```json
{
  "review_date": "2026-12-18",
  "mode": "design_doc",
  "languages": [
    "Python",
    "QML",
    "C++"
  ],
  "scope": "RigidRBF guide editing and affected checkpoint consumers",
  "patterns_in_use": [
    {
      "pattern": "Layered architecture",
      "category": "architectural",
      "location": "core/skin_pipeline.py",
      "assessment": "well_implemented"
    },
    {
      "pattern": "Command",
      "category": "behavioral",
      "location": "application/command_sets/skin.py",
      "assessment": "partially_applied"
    },
    {
      "pattern": "Strategy",
      "category": "behavioral",
      "location": "application/skin_stages.py",
      "assessment": "well_implemented"
    },
    {
      "pattern": "Adapter",
      "category": "structural",
      "location": "application/guide_attachment_audit.py",
      "assessment": "partially_applied"
    },
    {
      "pattern": "Dependency injection",
      "category": "modern",
      "location": "application/context_services.py",
      "assessment": "well_implemented"
    }
  ],
  "recommendations": [
    {
      "opportunity": "Explicit action and target",
      "pattern": "Command",
      "location": "Guide intent and caller adapters",
      "impact": "high",
      "priority": "high"
    },
    {
      "opportunity": "Per-checkpoint transport",
      "pattern": "Strategy",
      "location": "Conciliator and dispatch",
      "impact": "high",
      "priority": "high"
    },
    {
      "opportunity": "Independent proposal and audit",
      "pattern": "Ports and adapters",
      "location": "Guide worker",
      "impact": "high",
      "priority": "high"
    },
    {
      "opportunity": "Shared result packaging",
      "pattern": "Adapter",
      "location": "Guide publication",
      "impact": "medium",
      "priority": "medium"
    }
  ],
  "anti_patterns": [
    {
      "anti_pattern": "Implicit default action",
      "location": "application/skin_jobs.py",
      "issue": "Skeletal fall-through"
    },
    {
      "anti_pattern": "Duplicated dispatch",
      "location": "application/candidate_guides.py and application/skin_job_intents.py",
      "issue": "Inconsistent decisions"
    },
    {
      "anti_pattern": "Hidden dependency",
      "location": "application/guide_pose.py",
      "issue": "Sequence-wide method and unresolved tissue"
    }
  ],
  "counts": {
    "patterns_in_use": 5,
    "opportunities": 4,
    "high_priority": 3,
    "anti_patterns": 3
  }
}
```
