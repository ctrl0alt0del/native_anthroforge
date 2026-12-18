# RigidRBF implementation design

- Task branch `codex/rigidrbf-design`, integration branch `main`
- Review baseline local `main` at `9e3ea484`. Documentation branch starts at published `439e1c2c` to keep unrelated local work private.
- In progress · 2026-12-18 UTC+02 · Desktop design session

## Outcome and acceptance

Define the implementation and verification sequence for the agreed RigidRBF guide update. Scope covers the route decision, numerical work, binding and job lifetime, validation, storage and necessary client changes. The change is documentation only.

## Decisions and relevant files

The latest interview answers take precedence over RigidRBF Draft 0.2. Only an explicit user action may trigger Full rebuild. Preserve the current Calculate Bones optimizations, tolerance and checkpoint behavior outside the new route. See [guide workflow](../skin_workflow.md) and [shortcut fitting](shortcut-fit-release.md).

## Current state and verification

Verified the two Git revisions and inspected the working trees. The source application remains unchanged. No executable validation or builds are planned for this documentation task.

## Next actions and recovery inputs

Write the implementation design and scoped pattern review, then verify references, decision coverage and Markdown. The supplied Draft 0.2 and prototype measurements live outside Git. Keep local assets and private review artifacts out of the branch.
