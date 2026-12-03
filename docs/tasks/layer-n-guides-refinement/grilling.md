# Layer-N guiding surfaces · grilling decision record

Confirmed after five rounds and 32 questions. This records product decisions and the proposed application of the existing save policy. The [refinement report](README.md) contains the evidence and outstanding engineering verification.

## Guide and authoring

- One document owns one Guiding Surface with one ordered layer collection. Layer 0 is the skeletal enclosure. Every VCP authored on layer N contributes to the common layer N+1. Independent peers can be authored in batches.
- A complete VCP, all its geodesics, boundaries, holes and interior belong to one support layer. An individual shared geodesic cannot move across layers. A region that requires a different supporting layer needs a separate construction and VCP.
- A landmark follows the material on its chosen layer when an underlying muscle moves away. Use known material correspondence through deformation and remeshing. Surface an ambiguous attachment or interior for repair.
- Each project remembers a single active layer across its Desktop workspaces. This setting determines the layer for newly drawn elements and their snapping. Explicitly switching it discards unfinished strokes. Creating another guide leaves the selection alone. Existing objects can be edited or deleted from any layer. Geometric edits snap to the object's own layer.
- An operation needing a surface hit waits for the addressed guide and its prerequisites to become current. Operations needing no hit, including deletion and numeric edits, stay available during rebuilding. Accepted lower layers remain usable while higher layers rebuild. Failed descendants retain their last accepted results for inspection.
- Authoring commands explicitly address layers independently of Desktop selection. Retire pairwise stacking controls and the separate skeletal and tissue guide-build commands. Retain eligible buried closed loops and opt-in open FLOW curves for Final topology where projection can be verified. Flag an unusable projection. Paint boundaries alone confer no topology role.

## Covering order and layer lifetime

- Two muscles authored on the same support may intersect in volume. Report the overlap and allow publication if the next guide passes its enclosure checks. Surface contact is valid. If an upper muscle penetrates a lower one beyond geometric tolerance, block that raised guide and keep its previous accepted result.
- Final Skin targets the highest-numbered layer. A bones-only project uses layer 0. The drawing selection is independent of the Final target. Retain compatible Final topology and deformation reference.
- Create successors as needed. An empty layer can pass through the shape below it and retain its identity. The author can explicitly delete an empty nonroot layer. Move affected constructions to the identical preceding guide only with explicit approval and successful binding checks, in one undoable edit. Surviving layers keep their identities as their numbers change. If deleting the active layer, explicitly select the new active target.
- The first release needs neither manual layer insertion nor arbitrary drag reordering. Previous VCP formats, including 0.4.4 guided VCPs, are unsupported. The existing separate bones-only extraction workflow is preserved.
- For a partial import between new-format projects, offer the supporting anatomy or an explicitly chosen destination with footprint review. Show the dependency set before import. Include all lower supporting layers if a smaller set cannot be verified. Saved footprint overlap alone cannot establish the minimum.

## Moving a whole VCP

1. The author selects the muscle and destination. Capture its identity, properties, source bindings, and last evaluated landmark positions. A construction shared with a muscle outside the move blocks the move and identifies the shared source.
2. Remove the muscle's contribution from its source for the guide calculation. The destination rebuilds with that contribution absent. The muscle and its bindings remain available for cancellation.
3. Once the destination is current, enable **Place**. The author initiates placement. Re-snap from the captured positions, rebuild geodesics and footprint, and let the author correct any ambiguous hit.
4. Confirming a valid footprint commits one undoable move. **Cancel move** restores the muscle to its original layer, including if the rebuild fails.

## Final Skin and saving during the move

For Q31 the author delegated the implementation choice. Keep displaying the last accepted Final Skin during the move. Build the destination guide for placement. After Place, run the ordinary Final update if enabled. On Cancel, reuse the accepted Final when its inputs are still current.

For Q32 use the existing save and recovery rules. Place prepares a reviewable footprint. Confirm placement commits it. While the destination is rebuilding or awaiting placement, the working guide excludes the muscle, and the last committed project still owns it on the source layer. A committed snapshot saved in this interval reopens with the muscle on its source. A snapshot saved after committing the move reopens with it on its destination. Running calculations use the ordinary wait or checkpoint policy. Recovery captures committed state. An open edit transaction is subject to the application's existing commit-or-cancel guard.

## Implementation verification

The [0.4.5 qualification record](../layer-n-guides-045-implementation.md) documents the oblique geometry, material recovery, per-layer publication, batched edits, Final Skin, desktop results and limits of the regression sweep.

