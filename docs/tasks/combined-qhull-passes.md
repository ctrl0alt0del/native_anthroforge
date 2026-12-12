# Combined Qhull passes for guide building

- Task branch `codex/combined-qhull-passes`
- Integration branch `main` from `41a5e045`
- In progress on 2026-12-12, Europe/Bucharest, desktop

## Outcome and acceptance

Specify a single rib cage and sternum pass, its settings and SCP menu, and a
source-independent build tree. Include checkpoint dependencies, code ownership,
compatibility and observable acceptance cases. Documentation only.

## Current state and next actions

The [earlier batching study](scp-guide-batching.md) distinguishes shared hulls
from joint solves. The current worker restores cumulative enclosure prefixes.
Trace the settings, runtime and result consumers, then specify the interaction
between logical dependencies and those prefixes. Review links and the diff.

## Verification and recovery

Inspected published main and the enclosure worker. No build or runtime test is
needed for the specification. No local geometry is required to resume writing.
