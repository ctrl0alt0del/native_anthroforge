# Place curve points on visible guide surfaces

- Branch `codex/curve-guide-snap` from `main` at `ed006f6e`
- In progress on Windows desktop, 2026-12-14 (Europe/Bucharest)

## Outcome and acceptance

Reproduce Draw on → Surface with Ctrl in Place curve points. Verify that the preview,
draft and finished curve use the visible guide, respect selection and visibility, and
preserve existing depth fallback, offset, asynchronous confirmation and one-step Undo.

## Current state and next steps

The overlay forwards the snap modifier. Drawing captures the anatomy-only snap list in
`desktop/drawing_context.py`. Check the shared surface providers and confirm with a
real guide and pointer events before changing capture. Tests and GUI checks pending.
Use the project Python environment and native libraries from the matching 0.6.0 portable.
