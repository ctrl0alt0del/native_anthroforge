# RigidRBF guide implementation

- Task branch `codex/rigidrbf-design`, integration branch `main`
- Review baseline local `main` at `9e3ea484`. Documentation branch starts at published `439e1c2c` to keep unrelated local work private.
- 0.6.4 source candidate · 2026-12-18 UTC+02 · Integration pending

## Outcome and acceptance

The [implementation design](../review/rigidrbf-implementation.md) defines checkpoint decisions, the numerical contract, lifecycle, clients and eight test-first increments. The [pattern review](../review/2026-12-18-anthroforge-pattern-review.md) maps those choices to existing components, risks and alternatives. The design checkpoint is `89b12e2b`.

## Decisions and relevant files

The interview decisions in section 1 of the design supersede conflicting text in RigidRBF Draft 0.2. Only an explicit user action may trigger Full rebuild. Keep the [current workflow](../skin_workflow.md) outside that change and preserve [Calculate Bones](shortcut-fit-release.md). In particular, test that opening Paint cannot initiate an implicit Full rebuild.

## Current state and verification

- Reviewed the local main source, guide contracts, supplied prototype evidence and three design skills. Cross-checked the documentation branch against local main. Its application differences are confined to AVBD memory recovery and failure reporting. Preserve that local work.
- Windows source checks used `git diff --name-only 439e1c2c..9e3ea484` and focused import and call-site searches. An isolated CPython 3.12 probe verified the installed numerical versions and exercised the geometry and linear algebra APIs in the design.
- Checked Markdown links, table structure, Q1–Q14 coverage, final explicit-only rule, machine-readable review counts and staged whitespace with `git diff --cached --check`. That initial design checkpoint contained documentation only. Later implementation and verification are recorded below.

## Next actions and recovery inputs

Implementation requested following design. On Windows the 0.6.3 bundled runtime and development Python passed all 29 baseline cases across guide attachment lifecycle, automatic pipeline, fit reuse and penetration margin. See the [candidate evidence](../review/rigidrbf-validation.md) for the implementation and limitations. Integration into main awaits approval.

External inputs are `RigidRBF-Specification.md` Draft 0.2, `auto-region/rigidrbf.py`, `auto-permissions/feather.py`, the contact studies and retained test measurements under the supplied benchmark root. Draft SHA-256 `2f68ab135d3b35aec7f6cb6be0df809b3bf10427d60b39c2656385af5164a531`. Use an isolated copy for reproduction. Keep private review logs and benchmark assets out of Git.

### Route guide updates through explicit checkpoint decisions

One-shot addressed build, migration metadata, paired versions 26/27, project setting and ordinary job admission in place. Three failures before changes, 32 focused tests now pass. The adapter still uses existing transport until the numerical step is wired, so the interim route label does not verify numerical execution. Nine unrelated baseline function-length failures remain. Next port and test the numerical engine and independent correction loop.

### Integrate joint RigidRBF solving and independently audited guide publication

Ported the standalone solver and the projected permission and taper experiments. Integrated pre-lift tolerance checks, targeted correction, worker-local cache leases, mixed checkpoint dispatch and isolated fit handling. In a scratch directory, the 62,455-vertex archived checkpoint passed the native margin and shell audits for all 20 study entries, nine direct unlabelled edits and five hand motions. Zero lifts on the 20 entries. One 802-vertex setting box experiment gave 0.078 s median from edit through publication and 3.57 s for the explicit build command. No general speedup claim. Inspected an offscreen QML frame and changed the project control from Fast to Full without warnings. Targeted 54-case follow-up passed. Broader regression suite in progress with failures, including five checks confirmed on unmodified local main. Still need final regression review, release documentation and packaging checks. No merge or release authorized.

### Preserve pending guide structure and reject obsolete or partial updates

A restore could hide a pending batch, a partial Full rebuild could publish over existing work and an isolated Update export could ignore a blocked guide. Reproduced all three, then checked the fixes alongside worker admission, Manual, retry and mixed prefix reuse. 217 focused cases passed in 70.59 s. Applied settings remain available to batch inspection and Calculate Bones. The offscreen Guide tray showed the stale checkpoint reason after Fast to Full and Undo restored Fast. A separate independent replay returned the same coordinates in all 34 cases. Full test suite still in progress. Integration remains pending.

### Isolate legacy fits and verify cancellation and driver coverage

Set source version to 0.6.4. No tag or portable release. Added cancellation during binding, zero-support reporting, agreement between retained reference and checkpoint kind, and an explicit predicates packaging check. The two-body fit fixture had a vertex without a permitted local driver. RigidRBF correctly rejected the live pose. The Calculate Bones comparison now uses a retained legacy reference on both sides and checks actual publication. The migrated isolated sampling test stays on the new reference. 37 related tests passed. Stopped the earlier repository-wide run at 65% because it loaded a superseded source tree and already had numerous failures. Next verify the final candidate with local main in a scratch tree.

### Record 0.6.4 RigidRBF behavior and validation evidence

Implementation checkpoint `2274f523` combined cleanly with local main `9e3ea484` in a private integration tree. The [verification record](../review/rigidrbf-validation.md) includes the 288 passing test selection, the earlier interrupted broad suite, baseline failures and the [34-case replay plus depth control](../review/rigidrbf-cases.csv). A desktop offscreen run verified explicit replacement and both undo steps. Python function lengths, local links, source versions and whitespace were checked. No merge, main publication, release tag or package. Await approval before integration. Keep local AVBD changes intact. Run portable qualification against the correct published main release when authorized.
