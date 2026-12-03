# Attachment propagation: DTOs, traversal, calculation and publication

**Status:** Proposed contract and pseudocode, 3 December 2026. This is not an implemented API or a qualified guide-deformation algorithm.

**Scope:** First refactor from [the optimization plan, section 6.8](guided-surface-update-optimization.md#68-initial-refactor-boundary-and-remaining-decisions): existing SCP attachment behavior and SCP-to-guide point batches. Guide-to-VCP integration is deferred; existing VCP evaluation remains operational.

**Execution requirement:** numerical propagation must support a CUDA backend through the same mathematical contract. The CPU interpreter below specifies reference behavior, not a requirement to iterate on the host or download intermediate values. Section 13 defines the packed device representation, asynchronous execution and integration boundaries.

**Confirmed attachment-domain contract:** attached SCPs retain topology, indexing and element identity during ordinary edits. Domain changes require full affected recapture/rebuild through the construction lifecycle. General SCP remesh correspondence is consequently excluded from the ordinary propagation/CUDA path. This corrects the earlier proposal to preserve that current-code behavior. See the [Boolean usage audit](scp-boolean-usage-audit.md) for the existing enforcement gap and remaining Boolean consumers.

The service gathers mathematical descriptions from both sides of an attachment, joins them using retained binding identities, compiles a dependency graph, evaluates its numerical operations and distributes accepted results. An actor can supply both parent and child descriptions. Actor identity is needed for routing and diagnostics, but actor type is absent from the numerical graph.

## 1. Responsibilities and lifetime

```text
Document adapters                    Attachment service                Coordinator
-----------------                    ------------------                -----------
describe parent outputs ------\
describe child responses ------> join + compile numerical graph
read retained bindings -------/            |
                                          v
owned numerical inputs ------------> evaluate ready waves
                                          |
                                          v
build candidate patches <----------- result slots + outcomes
           |                                                              |
           +------------------------------------------> validate + publish
                                                                    notify once
```

The diagram describes responsibilities, not additional processes or queues. The existing coordinator owns prepare/execute/publish, cancellation, prerequisites and acceptance. Its publication units remain intact. A guide update requiring correction is published after correction and validation; transported vertices are an intermediate candidate.

There are three lifetimes:

| Lifetime | Data | When it changes |
| --- | --- | --- |
| Retained definition | Indexed bindings, attachment-domain generation, reference assets, captured offsets and local attachment bases | Initial capture, structural construction, domain-changing recapture/rebuild or explicit authored rebind |
| Compiled plan | Slot layout, operations, dependency edges, batching, routing layout | Attachment relationship or mathematical response/layout changes |
| Evaluation | Current geometry leases, source values, candidate outputs, statuses and read revisions | Each affected value update |

A compiled-plan revision is not the guide's construction generation. Recompiling an attachment plan does not reconstruct a guide. Binding/reference arrays are shared immutably; gathering DTOs need not copy meshes or recapture bindings.

## 2. Mathematical vocabulary

Pseudocode uses column vectors. `A @ B` applies `B` first. Mesh coordinates are local; attachment support frames and calculated placements are world-space unless a field explicitly says otherwise. Units are the document's geometry units. A `ValueRef<T>` names either a captured external value or an operation output, never a callback into an actor.

```text
ValueRef<T> = External(output_key, expected_type=T)
            | Produced(slot_key, expected_type=T)

Geometry = immutable vertices + faces + material-correspondence data
Lease<T> = owned lifetime reference to immutable T
SupportFrame = { position: Vec3, basis: OrthonormalBasis } # both world-space
Outcome<T> = Success(T) | Failed(reason, binding_ids) | Blocked(input_ids)
```

`output_key`, `slot_key`, `source_key` and binding IDs are opaque identifiers. Mathematical types, shapes, coordinate spaces and attachment-domain identities are checked by the assembler. A geometry lease includes current coordinates and the fixed indexed surface domain. Domain identity includes its generation and element/indexing contract; matching counts alone is insufficient. Resource handles alone are not persistent identities or revision tokens.

## 3. What the parent supplies

```text
ParentDTO:
    source_key: SourceKey
    kind: FRAME | SURFACE
    world_from_owner: ValueRef<AffineTransform>
    instance_from_world: ValueRef<AffineTransform>  # identity or reflection
    owner_from_geometry: ValueRef<AffineTransform> # includes geometry offset
    current_geometry: ValueRef<Lease<Geometry>>?   # required for SURFACE
    material_domain: MaterialDomainId?            # required for SURFACE
```

The parent provides its numerical state and capabilities. It does not enumerate or move children. A retained binding identifies which point on that source is used. Different bindings may retain different reference assets for the same current parent geometry.

For an attached SCP B, `world_from_owner` can be `Produced(B.pose)`. B's current local mesh can simultaneously be an external immutable input. Descendants then see B's newly calculated pose without requiring B to be mutated or queried again. A distinct physical/reflected instance gets a distinct source identity and explicit reflection data.

## 4. What the child and binding supply

Each child description is a homogeneous response block. A guide can export many blocks, each containing thousands of points; it does not create an actor or coordinator job per vertex.

```text
ChildDTO:
    consumer_key: ConsumerKey
    output: SlotSpec                       # type, coordinate space, row count
    binding_ids: ImmutableArray<BindingId>
    response: FramePlacement | PointPlacement | PinnedPointPlacement
    parameters: ParametersForResponse
```

```text
BindingDTO:
    binding_id: BindingId
    definition_revision: Revision
    source_key: SourceKey
    locator: FrameOrigin | MaterialLocation
    frame_rule: RetainedFrameRule
    offset_in_support: Vec3
    child_anchor_local: Vec3?               # frame placement only
    support_basis_in_child: OrthonormalBasis? # frame placement only

MaterialLocation:
    reference_geometry: Lease<Geometry>
    material_domain: MaterialDomainId
    address: RetainedMaterialAddress
```

For this scope, `RetainedMaterialAddress` contains the existing captured primary triangle vertex identities/barycentric weights and, when used, the secondary deformation-flow address in the same fixed domain. `RetainedFrameRule` carries the retained tangent hint and the established stable/flow frame policy. Reference geometry remains useful for capture and provenance; ordinary evaluation directly indexes the current coordinates. Reusing an address after indexing or domain replacement is prohibited: that change enters recapture/rebuild before dependent propagation.

The adapter decodes existing capture records without changing their meaning. The current 28-double record contains both support and child information; this DTO names those components explicitly. Neither side independently recreates them. Binding storage remains the authority, including effective temporary bindings during a shortcut gesture.

```text
FramePlacementParameters:
    baseline_pose: ValueRef<AffineTransform>
    follow_rotation: Boolean

PointPlacementParameters:
    output_space: WORLD                     # first version

PinnedPointPlacementParameters:
    baseline_pose: ValueRef<AffineTransform>
    current_anchor_local: ValueRef<Vec3>
    target_world: ValueRef<Vec3>
```

The baseline is an explicit value from the prepared edit state, not a mutable reference to the child and not an instruction to add another delta to the previous result. It preserves currently authored rotation/scale where the existing attachment policy requires that. `baseline_pose` and the newly produced pose are different slots, preventing an accidental self-dependency.

Pinned-point placement is the numerical response used for existing shortcut owner back-solving. It may have no ordinary forward binding; its anchor and target are explicit dependencies. Local anchor extraction and target resolution reuse the existing anchor kernels. A material anchor is resolved against current local geometry before placement; it is not assumed to be an unchanged vertex position.

The first guide experiment uses exactly one support binding per vertex. Frame blending, multiple simultaneous pins and new constraint solvers are not silently introduced by this DTO. Existing callers that need other response mathematics keep their established paths until that operation is explicitly represented and qualified.

## 5. Gathering both sides and retaining external routing

```text
GatheredDTO:
    parents: Map<SourceKey, ParentDTO>
    children: Array<ChildDTO>
    bindings: Map<BindingId, BindingDTO>
    external_values: Map<OutputKey, OwnedValueOrRequiredProducer>
    read_set: ReadSet
    definition_revision: Revision
    scope_generation: Generation

RoutingTable:                                # stays outside the worker
    result_slot -> { publication_unit, adapter, destination, destination_rows }
```

`scope_generation` identifies the lifecycle being evaluated, including the guide generation where applicable. It is checked for publication consistency, not used to choose a construction strategy. The routing table may know actor IDs and adapters; `GatheredDTO` and the compiled numerical graph have no live actor methods.

```text
function gather(snapshot, changed_outputs, dependency_index, unit):
    affected = dependency_index.forward_closure(changed_outputs)
    scope = dependency_index.unit_with_required_inputs(affected, unit)
    endpoints = export_endpoint_keys(scope, snapshot)
    data, routes = empty_descriptions(snapshot, scope), empty_routes()
    for participant in scope.participants:
        adapter = adapters.for_participant(participant)
        exports = adapter.describe(snapshot, endpoints, scope)
        data.add(exports.parents, exports.children, exports.external_values)
        routes.add(exports.routes)
    data.bindings = snapshot.bindings.read(data.required_binding_ids())
    data.read_set = reads_for(data, snapshot)
    return freeze(data), routes
```

Endpoint keys are allocated before descriptions are joined, so gathering order does not impose traversal order. `describe` reads both parent and child roles of a participant, without recursively invoking other participants. The empty description initializes the definition revision and lifecycle generation from that snapshot and scope. The dependency index includes nonbinding inputs of downstream correction jobs, such as obstacles; an SCP with no bound guide vertices can still invalidate guide correction.

The coordinator partitions the affected graph at existing producer/publication boundaries. Each prepared execution segment belongs to one existing publication unit; dependencies on another unit are external prerequisites. This keeps the common numerical representation without inventing a whole-scene acceptance transaction. An SCP hierarchy can be evaluated together inside its current batch; a dependent guide segment can consume its accepted results.

The index is maintained by the shared dependency lifecycle. Its forward closure identifies affected consumers; required unchanged inputs are added without recursively scheduling every unchanged ancestor for calculation. The compiled plan and export layout can be reused between ordinary edits, refreshing only changed values and required immutable leases.

## 6. The assembled numerical graph

```text
Operation:
    operation_id: OperationId
    kernel: RESOLVE_SUPPORT | RESOLVE_LOCAL_ANCHOR | PLACE_FRAME | PLACE_POINTS | PIN_POINT
    inputs: Array<TypedSlotRef>
    output: TypedSlotSpec
    parameters: ImmutableNumericalData
    binding_ids: ImmutableArray<BindingId>

PropagationPlan:
    operations: Array<Operation>
    producer_of: Map<SlotKey, OperationId>
    dependents: Map<OperationId, Array<OperationId>>
    waves: Array<Array<OperationId>>
    external_inputs: Array<TypedSlotRef>
    exported_slots: Array<SlotKey>
```

These are mathematical operation kinds. There is no `SCP_OPERATION`, `GUIDE_OPERATION` or `isinstance(actor)` in the worker. `RESOLVE_LOCAL_ANCHOR` takes owned geometry, geometry-to-owner transform and the existing retained anchor description, and returns the current owner-local anchor. Its numerical input signature is extracted from the existing shortcut kernel. `PIN_POINT.target_world` can read the position component of a resolved support-frame slot. Typed component views create a dependency on the whole producing slot. These operations are not actor callbacks hidden in `parameters`.

Every output slot has one writer. Placement following a temporary constraint writes a new slot, rather than overwriting a value while descendants read it. Multiple point blocks routed into one destination mesh must have disjoint destination rows; actual blending would require an explicit reduction operation. The compiler also expands nested source references, such as a surface's owner pose, into real dependency edges.

```text
function compile(data):
    validate_binding_sources_types_and_row_counts(data)
    graph = new_graph(data.external_values)
    for child in data.children:
        support_slots = lower_support_operations(graph, data, child)
        lower_response_operation(graph, child, support_slots)
    graph.connect_every_input_to_its_producer()
    graph.require_one_writer_per_slot()
    graph.require_all_inputs_defined()
    graph.waves = topological_waves(graph)
    return freeze(graph)
```

Lowering maps response kinds to registered mathematical kernels. For point blocks it groups support rows by source, reference geometry and frame rule, retaining a row map back to the child's output order. Support calculations with identical inputs may be shared; different binding offsets or reference assets must not be accidentally merged. Pinned-point placement uses its explicit anchor/target inputs instead of inventing a forward support operation.

## 7. Traversal: dependency waves, not an actor-tree walk

```text
function topological_waves(graph):
    pending = internal_predecessor_counts(graph)
    ready = sorted(nodes_with_zero_count(pending))
    waves, visited = [], 0
    while ready:
        wave, ready = ready, []
        waves.append(wave)
        visited += len(wave)
        for operation in wave:
            release_dependents(operation, graph, pending, ready)
        ready.sort()
    require(visited == graph.operation_count, "attachment dependency cycle")
    return waves
```

```text
function release_dependents(operation, graph, pending, ready):
    for next_operation in graph.dependents[operation]:
        pending[next_operation] -= 1
        if pending[next_operation] == 0:
            ready.append(next_operation)
```

Count distinct producer dependencies consistently when building `pending` and `dependents`. Several input slots supplied by the same predecessor must not create inconsistent counts. Cycle diagnostics report the involved operation and binding IDs. Shortcut back-solving is a directed placement operation with explicit target inputs, not a reverse edge added to an otherwise forward relationship.

Example: A is the edited source, B is attached to A, C to B, D independently to A, and guide point blocks attach to A, B or C. Assume their local geometry is already available:

```text
wave 0: resolve supports on A for B, D and guide-A
wave 1: place B; place D; place guide-A points
wave 2: resolve supports on B for C and guide-B
wave 3: place C; place guide-B points
wave 4: resolve supports on C for guide-C
wave 5: place guide-C points
```

The graph is more general than an SCP tree because an operation can consume multiple numerical inputs. The example waves are a deterministic reference implementation; a ready queue may start a dependent as soon as its own inputs complete. Batching compatible operations in a wave can use CPU threads or a GPU, without changing the DTO contract. A batch is not necessarily a separate application job.

If B's mesh must be generated using its newly resolved pose, that mesh is not a valid initial external input. The existing coordinator evaluates the pose/geometry producer stages first, then prepares the dependent attachment segment against the accepted outputs. A waiting segment declares those producer outputs as prerequisites. A numerical worker neither calls actors to generate a mesh nor substitutes an older mesh. Accepted boundaries may split the example into more than one job.

```text
function prepare_segment(snapshot, request, unit):
    data, routes = gather(snapshot, request.changed, dependencies, unit)
    required = data.external_values.required_producer_outputs()
    if required:
        return RequiresPrerequisites(required)  # existing coordinator handles these
    plan = plans.get_or_compile(data)
    return OwnedPayload(plan, data.lease_inputs(), routes, data.read_set)
```

The plan cache key includes response kinds, row layout and operation-relevant policy revisions, not only the SCP tree; current numerical values are bound separately. `OwnedPayload` retains lifecycle/definition provenance alongside the shown read set, and routing remains outside its worker-visible numerical view. Producer prerequisites must be current for the requested input revisions before preparing a runnable payload. A later preparation uses a fresh coordinated snapshot; the service does not append unrelated current values to an old immutable payload.

## 8. Calculation: material support, then consumer response

The support resolver returns an unoffset point and a basis. The response applies the binding offset exactly once. Existing APIs that return an already-offset frame must be adapted accordingly; adding the offset again would be a regression.

```text
function resolve_support(parent, binding, values):
    owner = values.read(parent.world_from_owner)
    instance = values.read(parent.instance_from_world)
    if binding.locator is FrameOrigin:
        return established_origin_frame(instance @ owner, binding.frame_rule)
    geometry = values.read(parent.current_geometry)
    world = instance @ owner @ values.read(parent.owner_from_geometry)
    return existing_indexed_frame(
        geometry, world, binding.locator.address, binding.frame_rule, offset=ZERO)
```

`existing_indexed_frame` denotes extraction of the existing fixed-domain frame mathematics: indexed triangle evaluation, retained frame coefficients, deformation-flow tangent handling and numerical failure behavior. The implementation must not route ordinary SCP edits through source-triangle searches or exterior recovery after remeshing. The producer/lifecycle enforces domain stability before this operation is scheduled. Reflected surface normals, tangent handedness and nonuniform transforms retain their established frame construction; a reflection matrix cannot simply be treated as a rotation quaternion. Numerical degeneracy is an attachment failure, not a reason to recapture silently.

For ordinary TRS placement, let the resolved support be `(p, B)`, offset be `o`, captured child-local anchor be `a`, and captured support basis expressed in the child be `C`. The frame-following rotation is `R = B @ transpose(C)`. With retained child scale `s`, place the child so that its anchor reaches `p + B @ o`:

```text
function place_frame(support, binding, parameters, values):
    baseline = values.read(parameters.baseline_pose)
    rotation, scale = existing_rotation_and_scale(baseline)
    if parameters.follow_rotation:
        rotation = support.basis @ transpose(binding.support_basis_in_child)
    linear = rotation @ diagonal(scale)
    goal = support.position + support.basis @ binding.offset_in_support
    translation = goal - linear @ binding.child_anchor_local
    if parameters.follow_rotation:
        return affine(linear, translation)
    return replace_translation(baseline, translation)
```

This illustrates the existing kernel's placement equation, including preserving the baseline linear part when rotation following is disabled. It is not a new decomposition policy for shear, signed scale or reflections. The implementation delegates these conventions to the existing kernel and compares its outputs directly before replacing any path.

```text
function place_points(supports, bindings):
    points = allocate_vec3_array(len(bindings))
    parallel_for row in range(len(bindings)):
        support = supports[row]
        points[row] = support.position + support.basis @ bindings[row].offset_in_support
    return points
```

For a guide point `x0`, capture stores `o = transpose(B0) @ (x0 - p0)`. Every evaluation computes `x = p + B @ o` from that retained definition. It does not compute `last_x + delta` and then replace the rest point. After AVBD correction, accepted geometry and any solver warm start are separate from this bind definition. The amount of correction and its objective remain the numerical experiment in the optimization plan.

```text
function pin_point(parameters, values):
    pose = values.read(parameters.baseline_pose)
    anchor = values.read(parameters.current_anchor_local)
    target = values.read(parameters.target_world)
    translation = target - linear_part(pose) @ anchor
    return replace_translation(pose, translation)
```

The shortcut adapter selects the existing effective placement sequence and exports its temporary binding provenance. The owner pin operation produces the pose used by descendants. Do not automatically run ordinary attachment placement after pinning and overwrite the anchor constraint, or run both in an order different from current shortcut behavior. Authored bindings are restored by the adapter's result mapping; numerical propagation never rewrites them.

## 9. Execution, failures and cancellation

```text
function evaluate(plan, owned_inputs, cancel):
    require_all_external_inputs_ready(plan, owned_inputs)
    values = ValueStore(owned_inputs, allocate_outputs(plan))
    for wave in plan.waves:
        cancel.throw_if_requested()
        parallel_for operation in wave:
            evaluate_operation(operation, values, cancel)
        barrier()
    cancel.throw_if_requested()
    return freeze_result(values.export(plan.exported_slots), values.outcomes, owned_inputs.provenance)
```

```text
function evaluate_operation(operation, values, cancel):
    if not values.inputs_succeeded(operation.inputs):
        values.block_output(operation, values.failed_inputs(operation))
        return
    try:
        cancel.throw_if_requested()
        output = kernels[operation.kernel](operation, values, cancel)
        validate_output_type_shape_and_finiteness(operation, output)
        values.succeed(operation, output)
    catch AttachmentFailure as error:
        values.fail(operation, error)
```

Cancellation propagates to the job; it is not translated into an attachment failure. Kernels must poll cancellation during long batches. Each operation owns its output and status, and the wave barrier completes writes before dependents read them. Expected numerical failures become structured outcomes with binding IDs; unexpected faults fail the job. Failed inputs block descendants, while independent branches can finish. Existing publication policy determines which units may accept those results. No failed or uninitialized output is published as valid geometry.

The result envelope attaches the prepared inputs' actual read revisions, binding-definition revision and lifecycle generation to the exported values and operation outcomes. The coordinator's input-read validation includes geometry assets, effective bindings, baseline values and reflection inputs, not only the edited SCP's revision. Exporting numerical inputs plus the plan and outcome IDs should allow replay without actors; the separate routing manifest supplies human-readable diagnostics.

## 10. Distribution and coordinated acceptance

```text
function distribute(completed_unit_result, routes, coordinator):
    unit = routes.require_single_publication_unit()
    candidate = route_owned_values(completed_unit_result, routes)
    patches = adapters.build_patches(candidate)  # pure; no actor mutation
    coordinator.accept_candidate(unit, patches, completed_unit_result.provenance)
```

```text
function accept_candidate(unit, patches, provenance):
    with existing_publication_guard():
        require_current_reads_and_generation(provenance)
        require_expected_destinations_and_complete_outputs(unit, patches)
        apply_existing_unit_acceptance_policy(unit, patches)
    emit_one_accepted_change_set(unit)
```

These names express integration with the current coordinator, not methods already implemented on it. The guard covers validation and acceptance together so an edit cannot slip between them. Validation also covers the complete result consumed by a unit, including unchanged rows used to assemble a mesh. Patch construction may allocate or fail without mutating live actors; mutation occurs only through the unit's existing acceptance policy.

`distribute` takes a completed unit candidate, not every raw transport result. An SCP adapter maps an output transform and outcome into evaluated pose, status and attachment provenance using its existing completion rules. For the guide job, completion includes a distinct numerical stage before distribution:

```text
function finish_guide_candidate(transport, prepared_guide, cancel):
    require_complete_successful_transport(transport)
    positions = assemble_points(transport, prepared_guide.unchanged_blocks)
    corrected = correct_enclosure(positions, prepared_guide.solver_inputs, cancel)
    validate_enclosure(corrected, prepared_guide.validation_inputs, cancel)
    return completed_candidate(corrected, combined_provenance(transport, prepared_guide))
```

This function belongs to guide-job composition outside the actor-independent attachment core. `correct_enclosure` denotes the separately qualified attachment-plus-correction policy; an attachment-only experiment explicitly selects zero correction frames. It takes topology/rest data, owned warm-start state and every declared obstacle/constraint input. Unchanged point blocks are previously evaluated binding targets whose dependencies remain current in the prepared snapshot, not positions copied from a corrected guide. A prior corrected guide may separately serve as a warm start. Only the final qualified candidate becomes an accepted guide; transport alone must not produce a premature guide-change notification.

When a later segment needs newly accepted geometry, it is prepared again from the coordinator's current snapshot and acquires fresh read revisions. Do not label worker-produced values as previously accepted external inputs, or attach the original pre-publication read set to a later job. A later-layer failure still leaves an earlier accepted unit usable, according to the current contract.

Adapters do not individually call `update_children()` after receiving results. The single accepted change set drives the shared dependency lifecycle. This avoids duplicate propagation and reentrant actor notifications. Undo/history, manual evaluation and variants remain under the current session's lifecycle. Persist stable bindings and asset identities; numerical slots and raw resource handles are rebuilt runtime data.

## 11. Trigger routing and performance boundaries

Boolean construction may remain in place. Its geometry producer must classify the accepted result as a value change or an attachment-domain replacement. This classification belongs before downstream attachment work is admitted, at the construction publication boundary currently represented by [construction_tasks.publish](../../src/anthroforge/application/construction_tasks.py). It applies to every geometry producer, not a Boolean-specific branch inside propagation.

```text
function classify_geometry_result(previous, candidate, producer):
    if previous is None:
        return DomainCreated(new_domain_generation())
    if producer.preserves_attachment_domain(previous, candidate):
        return ValuesChanged(previous.domain_generation)
    return DomainReplaced(new_domain_generation())
```

Every change record carries its resulting domain generation. `preserves_attachment_domain` compares topology, indexing/order and stable element identity, excluding ordinary coordinate/pose changes. It is a producer guarantee, not a test of whether a guide or its bindings look compatible. Equal vertex/triangle counts alone cannot establish it. A producer that cannot establish stable indexing reports domain replacement.

```text
function accept_geometry_result(source, candidate, change, provenance):
    with existing_publication_guard():
        require_current_reads(provenance)
        install_geometry_and_domain(source, candidate, change.generation)
        if change is DomainReplaced:
            invalidate_old_binding_generation(source)
            supersede_old_attachment_jobs(source)
        record_change_for_shared_lifecycle(source, change)
    dispatch_coalesced_changes()
```

The geometry and invalidation become visible together. `DomainReplaced` schedules affected recapture and guide reconstruction after required skeleton evaluation; it does not also emit an ordinary attachment-resolution request for the old domain. Several such changes in one update coalesce into the required reconstruction. The propagation worker receives only valid bindings for its declared generation and still rejects stale publication. It neither identifies Boolean meshes nor repairs their topology.

```text
function route_edit(change_set, lifecycle):
    if change_set.changes_scp_structure_or_attachment_domain_or_construction_definition:
        lifecycle.supersede_old_guide_generation(change_set)
        lifecycle.request_construction_after_skeleton_evaluation(change_set)
        return
    lifecycle.invalidate_attachment_outputs(change_set.changed_outputs)
    lifecycle.invalidate_declared_correction_inputs(change_set.changed_outputs)
```

This routes one coalesced edit transaction. Structural construction includes hierarchy resolution for the final evaluated skeleton; it suppresses resolution of the superseded guide. A change to attached SCP topology/indexing enters full affected recapture/rebuild, even if the SCP tree is unchanged. Known domain-changing authoring operations use that lifecycle explicitly; unexpected changes detected in generated geometry are intercepted before ordinary geometry publication and attachment scheduling. An explicit authored rebind follows its binding lifecycle. A numerical failure within the unchanged domain or failed correction is not converted into structural reconstruction. Publication revision checks do not choose that strategy.

The expected recurring work is updating changed input slots, evaluating the affected numerical closure, and publishing qualified results. Retain immutable bindings, geometry leases and compiled schedules. Partition guide rows into stable batches so an unchanged batch can be reused; route batch rows deterministically and verify complete coverage. Global correction can still touch the whole enclosure even when attachment transport is local. End-to-end measurements must include correction, validation, publication and the unchanged downstream VCP pipeline.

## 12. Verification before replacing application paths

| Case | Required observation |
| --- | --- |
| SCP A → B → C plus independent sibling | C uses B's newly calculated frame; the sibling has no false dependency on B. |
| Child also exports a parent surface | Descendants use its produced pose and the correct local geometry, without a live actor callback. |
| Newly generated intermediate geometry | Coordinator prerequisite is respected; no stale mesh enters a downstream segment. |
| Fixed-domain deformation | Indexed support frames agree with the existing direct attachment mathematics; no remesh lookup occurs. |
| Changed topology, indexing or element identity | Old bindings cannot enter ordinary propagation; full affected recapture/rebuild creates a new domain generation. Include equal-count reindexing and unexpected generated union changes. |
| Follow rotation, retained rotation/scale, deformation flow, reflected parent | Differential parity with current native placement, including frame/offset conventions. |
| Shortcut owner anchor and descendants | Correct existing order, preserved anchor and effective-binding provenance, authored settings restored. |
| Bind-point reversal and repeated sequence | Rest/bind data is unchanged by evaluation; drift and history-dependent policies are measured separately. |
| Point batches | Original row ordering and complete destination coverage; no duplicate writers or duplicated offsets. |
| Failed source or support row | Dependents blocked, independent work allowed, no invalid geometry accepted or hidden rebuild. |
| Edit, undo, cancellation or structural replacement during work | Stale candidate rejected before any unit mutation; resource leases survive until work finishes. |
| Different synthetic actor adapters, identical numerical inputs | Equal graph results; core imports and parameters contain no actor types or callbacks. |
| Ordinary edit versus structural/domain edit | Zero guide constructions for fixed-domain ordinary edits; one new guide/binding generation for a coalesced structural/domain change. |
| Guide correction and downstream VCP behavior | Guide publishes only after correction/validation; VCPs retain their established evaluation path. |

For source reuse, inspect [the SCP adapter](../../src/anthroforge/native/attachments.py), [shared point capture](../../src/anthroforge/native/point_attachments.py), [retained material frames](../../src/anthroforge/native/material_bindings.py), [the active native attachment implementation](../../native/src/attachment.cpp), [shortcut evaluation](../../src/anthroforge/application/shortcut_attachment_evaluation.py), [job contracts](../../src/anthroforge/core/jobs.py) and [the coordinator](../../src/anthroforge/application/coordinator.py). The migrated wave implementation is reference material, not proof that the active application already uses the proposed graph.

The traversal uses the standard DAG/topological-order requirement documented by [Boost.Graph](https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/topological_sort/topological_sort.html). The distinction between point-array and transform response mathematics also appears in [OpenUSD's skinning query](https://openusd.org/release/api/class_usd_skel_skinning_query.html). These are design precedents; neither library is a proposed new dependency.

## 13. CUDA execution contract

The frame and point calculations can run on CUDA. The operation graph also permits dependency-ordered GPU execution: different branches and rows in a point batch are independent, while parent-to-child dependencies remain ordered. Gathering actor descriptions, compiling dependencies and publishing accepted changes remain coordinator/CPU responsibilities. CUDA support requires lowering the numerical graph into device data and kernels; placing the current Python/C++ objects behind a backend interface is insufficient.

### 13.1 Logical DTOs versus packed device data

The DTOs above remain the application-facing mathematical contract. The backend owns its compiled executable, numerical buffers and resource lifetimes:

```text
NumericalBackend:
    compile(logical_plan, capabilities) -> Executable
    submit(executable, owned_inputs, requested_outputs) -> ExecutionTicket

ExecutionTicket:
    completion_event
    owned_output_buffers
    status_buffer
    input_provenance
    leases_until_completion
```

Both a CPU reference executor and a CUDA executor implement this boundary. `submit` is asynchronous; CPU-visible results are materialized only after completion where required by the next consumer or publication. It can instead return an owned device output to another compatible GPU stage.

```text
PackedDevicePlan:
    batches[]                    # homogeneous kernel kind and row ranges
    input_slot_indices[]
    output_slot_indices[]
    dependencies[]               # ordered batches or CUDA Graph edges
    source_indices[]
    binding_record_arrays[]
    geometry_offsets_and_counts[]
    triangle_vertex_indices[]    # fixed primary/secondary attachment addresses
    barycentric_weights[]
    reference_and_current_buffers[]

BufferView:
    allocation_id, byte_offset, element_type, count, stride
    content_revision
    memory_owner                 # process, device and CUDA context for device data
```

These are flat buffers, numeric indices, offsets and explicit ranges, not Python dictionaries, actor references, CPU mesh-registry handles or pointer-rich `std::map` structures. `BufferView` ownership metadata is managed by the backend; kernels receive validated device pointers and scalar dimensions. Use layouts that make adjacent threads access adjacent rows where practical, and group by numerical operation/material rule to limit divergent branches. Keep the existing double-precision contract initially; changing to float is a separate measured accuracy decision. Validate integer index widths before packing.

An executable specializes batches and dependencies, not actor types. The CPU reference must implement the same statuses and mathematical policies. Backend selection is an execution decision; it never selects guide reconstruction or changes binding semantics.

### 13.2 Mapping the current operations

| Operation or stage | CUDA suitability | Work required |
| --- | --- | --- |
| Frame-origin and direct triangle support resolution | Suitable for batched kernels | Port the existing frame, normal, offset, reflection and degeneracy conventions. |
| Frame placement, pin placement and point placement | Suitable for batched kernels | One logical item per row/thread initially; fuse support and placement when no other operation needs the intermediate frame. |
| SCP topology/indexing changes | Outside ordinary propagation | Full affected recapture/rebuild establishes a new fixed domain; no remesh-search CUDA kernel is required for this path. |
| Dependency compilation and actor routing | Keep on CPU | Compile once per relevant plan/layout change and reuse for edits. |
| Geometry-producing stages | Explicit producer boundaries | Keep existing CPU producers initially; upload their changed outputs before dependent device work. |
| Guide correction | Existing CUDA machinery is relevant | Integrate ownership and execution with the solver runtime; current process boundaries do not supply shared device buffers automatically. |

The earlier concern about porting [triangle_material_frames.cpp](../../native/src/triangle_material_frames.cpp) and [exterior recovery](../../native/src/triangle_material_exterior.cpp) is superseded for ordinary attached-SCP updates by the fixed-domain contract. Those CPU routines remain current-code capabilities, not requirements of this CUDA path. Enforce topology/indexing stability and route changes into recapture/rebuild before replacing their current dispatch; simply deleting recovery while allowing remeshing would be incorrect. Other consumers and initial confirmed capture may retain CPU geometry services independently. See the [usage audit](scp-boolean-usage-audit.md).

### 13.3 Dependency execution without host synchronization per wave

```text
function submit_cuda(executable, inputs, requested_outputs):
    run = executable.acquire_owned_run_buffers(inputs.provenance)
    enqueue_changed_input_uploads(run, inputs)
    enqueue_execution(run, executable.cuda_graph_or_stream_batches)
    enqueue_requested_host_copies(run, requested_outputs.host_values)
    completion = record_event(run.stream)
    return execution_ticket(run, completion, requested_outputs)
```

`enqueue_execution` dispatches typed batched kernels; it does not call the Python `evaluate_operation` function for every row. A single CUDA stream provides sequential dependencies for an initial implementation. Cross-stream branches require events or explicit CUDA Graph edges. The conceptual wave barrier becomes a device execution dependency, not a `cudaDeviceSynchronize()` and CPU readback after every wave. A normal kernel's block barrier cannot synchronize an arbitrary whole attachment graph; separate dependent launches or a qualified graph implementation provide that ordering.

Stable batch layouts are candidates for CUDA Graph replay, amortizing repeated submission setup. Changed values can be uploaded into retained buffers; execution-layout, capacity or pointer changes require a supported graph update or new executable. Fixed-domain SCP updates retain connectivity/indexing, while actual domain changes use recapture/rebuild. A device executable may also change for execution-only reasons without rebuilding the guide. Verify runtime/toolkit support against the packaged application before choosing graph-update APIs. [NVIDIA CUDA Graphs](https://docs.nvidia.com/cuda/cuda-programming-guide/04-special-topics/cuda-graphs.html)

Kernels write per-item status codes and diagnostic indices; they do not throw host exceptions or invoke actor callbacks. Dependent kernels check producer statuses before reading outputs. Cancellation prevents new submissions where possible; already queued work may finish and have its result discarded. Prompt interruption of a long batch requires a separately designed bounded-work/cooperative mechanism. Never release or overwrite buffers used by an in-flight run. An executable with mutable graph parameters or shared scratch storage must be serialized or have an independent in-flight instance.

### 13.4 Residency and the current AVBD boundary

Keep retained bindings, reference geometry, current coordinates, indexed topology and intermediate results resident across value edits where their revisions permit reuse. Upload changed transforms or coordinate buffers, not an unconditional complete scene. A domain-changing recapture/rebuild installs a new generation and supersedes old device work; it does not continue evaluating the old indexed bindings. Use owned pinned staging buffers when transfer overlap is required; lifetime extends through the completion event. [NVIDIA asynchronous execution](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/asynchronous-execution.html)

The target guide pipeline is device transport → device correction → required validation/output transfer. This removes an intermediate GPU-to-CPU-to-GPU round trip only when those stages share a compatible memory/execution owner. The current [AVBD bootstrap](../../src/anthroforge/avbd_runtime/bootstrap.py) and [worker](../../src/anthroforge/avbd_runtime/worker.py) use an isolated interpreter and file-based orchestration around the bundled numerical runtime. The main [native build](../../CMakeLists.txt) currently declares C/C++, not CUDA. A new attachment CUDA module needs build/packaging integration, and resident handoff to AVBD needs an explicit runtime change.

The first option to investigate is running the attachment device stage inside the same numerical worker/context as correction, with a reusable session for consecutive edits. This preserves isolation while allowing owned buffer handoff. A separate-process design would instead need supported interprocess memory/event sharing or explicit copies, with measured cost; a raw device pointer from one process is not a portable DTO. Renderer sharing is also a separate integration requirement. Existing CPU mesh publication may still require a final download.

### 13.5 Qualification and useful acceleration

1. Extract the logical contract and CPU reference behavior, while adding a small CUDA vertical slice for support/frame/point placement against the same packed inputs. Prove device execution before treating the first refactor as CUDA-capable.
2. Enforce the fixed attachment domain at authoring and geometry publication. Qualify topology/index changes, including output changes caused by Boolean construction, as recapture/rebuild cases. Existing tests that preserve an old SCP attachment across changed union triangulation must be revised to this confirmed contract, not ported as ordinary-update requirements.
3. Compare current direct CPU mathematics, the refactored CPU executor and CUDA on the supplied SCP inventory and representative guide batches. Include pose-only and fixed-domain deformation, reversals, reflected parents, shortcut pins, degeneracies, cancellation and structural/domain replacement. Compare statuses and geometry with declared tolerances; bitwise identity is not assumed. Report any remaining CPU capture/producer work and transfers separately.
4. Measure cold setup separately from warm consecutive edits. Record gather/compile, packing, uploads, GPU support resolution and placement, downloads, correction, validation and publication, plus downstream VCP time. Include peak resident memory, p50/p95 latency, transfer counts and CPU/GPU crossover for small batches.
5. Qualify shared residency with correction, then use graph replay where measured submission overhead warrants it. Fifty-eight SCP transforms alone may not amortize GPU overhead; dense guide-vertex batches are the primary initial throughput candidate. This is a hypothesis until measured.

The acceptance criterion is equivalent behavior and a meaningful improvement in complete accepted-update latency. CUDA support is now an architectural requirement; a particular batch is not promised to be faster on a GPU. The contract permits explicit workload-based CPU/CUDA selection and preserves the same actor adapters, binding definitions and publication rules.

**Continuity:** Documentation contract only. CUDA feasibility and backend boundaries have been checked against current source and NVIDIA documentation. Boolean producers remain supported; they report domain replacement before ordinary attachment admission, and the shared lifecycle handles recapture/rebuild. [The Boolean audit](scp-boolean-usage-audit.md) records current consumers and enforcement gaps. No topology enforcement, Boolean removal, CUDA kernel, GPU parity test or new timing result is delivered by this revision.
