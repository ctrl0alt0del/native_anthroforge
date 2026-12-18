# Batched Follow Geometry

Use batches to build a skeletal guide in fewer AVBD solves. A batch can include
the root, several branches or just a few SCPs. It does not change the anatomy
tree. Ordinary **Follow Geometry**, standalone sibling passes and **Fill Region**
remain available. [Connect chains](#connect-chains) supplies fill geometry for
an ordered set of paths in a batch.

## Connect chains

Select a bone in the region. In **Guide settings → Contributor**, choose
**Connect chains…**. Choosing **Fill Region** also opens the editor.
The first query computes joint positions in the background.

1. Check **Region**. It shows the root of the search, which can be several
   joints above the selection. Pick a different ancestor to expand or narrow
   the search. Name the **Group**. Its name also appears under **Batches**.
2. Check the numbered paths. The detector uses the tree and evaluated shapes.
   It can skip a short side branch, for example a small bone alongside a
   longer path. Choose **Add chain** or **Remove** to correct membership.
   Choose **Tip** first, then an ancestor as the **Base**. Two chains can
   have different parents. They cannot share a bone. Use the arrows to
   change their order.
3. Under **Fill between**, choose the neighboring numbers to connect. Moving
   a row changes which paths occupy those positions. Removing an interior
   chain leaves the new gap unchecked.
4. Choose **First joint** to follow the first joint as the skeleton changes.
   For a custom position, drag a handle in the diagram, move the slider or
   enter a percentage of the distance along the chain. A single bone starts
   at 50%. A chain has one position shared by both adjoining fills.
5. **Apply** records a single undoable edit. Choose **Rebuild** on the affected skeletal checkpoint to apply a changed chain to an existing guide.
   Reopen a member to edit the saved paths. **Auto-detect** restores suggestions
   in the editor. **Cancel** discards local edits. **Clear fill** removes the
   bridges and leaves the group as a regular batch.

For the optimized BodyParts3D tree, selecting a metacarpal searches from
the radius. Selecting a metatarsal searches from the talus. Neither anatomical
names nor a fixed number of chains are required.

Chains use individual hulls. Release members from conflicting combined passes
or other batches before adding them. The same paths apply independently to
matching generated mirrors. The diagram shows projected bone outlines and the
requested fill. A disabled gap omits its bridge. Closely spaced padded bones
can still touch after remeshing and relaxation. Check the rebuilt guide.

Projects with connections use format 22, or 23 with packed history. They need
a build that supports Connect chains. A batch without connections keeps its
existing format unless another saved configuration still contains bridges.

## Create and apply a batch

1. Open an SCP's tree menu and choose **Add to batch…**, or select **Batched
   Follow Geometry** in its contributor settings. Choose a batch or give a new
   one a name. Cancel leaves the old assignment intact.
2. Open **Guide settings → Batches** or click the sliders beside the batch name
   in **Contributor**. Check the batch, SCP count, hull count and rebuild status.
   In **Surface**, pick General, Hands or Feet. Adjust the four surface values
   directly and expand **Smoothing** for the other parameters.
3. Use **Passes** to combine SCPs into a Qhull pass. Use **Remesh** to assign
   a whole hull to a group. At narrow widths, switch views with the selector
   below the rebuild status.
4. Choose **Rebuild** to apply structural edits or pending numerical settings
   to an existing guide. A failed action keeps its previous instance. A
   successful replacement detaches its dependent work. See the
   [guide workflow](skin_workflow.md#choose-how-an-existing-guide-follows-edits).

A batch includes each chosen owner and its generated mirrors. New children stay
outside the batch until explicitly added. They can inherit ordinary Follow
Geometry. The build follows the current tree. A batch that depends on one of
its own external descendants creates a cycle. Move the intervening SCP into the
batch or split the batch to restore a valid order.

**Batch actions** (… beside the batch name) lets you create, rename or delete
a batch. A new batch becomes the selection. Editing a value keeps that batch
active. Use the reset arrow beside a modified preset to restore its defaults.

In **Passes**, create the first pass directly. Use **Pass actions** (… beside
the pass name) to create another or dissolve the selected pass. Choose an SCP
to add or remove it. Expand the member count to see all names. If a batch or
pass name is taken, correct it in the open dialog or press Escape to cancel.

After deleting an applied batch, **Removal pending rebuild** lists its name
until the corresponding change is accepted. Undo restores the batch. The
notice also appears when the last batch has been removed.

## Pick the unit of work

| Control | Effect |
| --- | --- |
| Combined Qhull pass | One convex hull for the selected inputs. Within a batch, members can have different parents. Standalone passes still require siblings. |
| Split by mirror rule | One hull for the originals and one per rule. Every member must have matching rules. Shared mode permits different rule sets. |
| Remesh | Choose a whole hull and a named group. A separate mirror hull can have its own assignment. Automatic is the remaining set. |
| Batch | One solve and checkpoint for all its additions, including every disconnected contour. |

Each connected component within a remeshing group is processed independently.
Two small components can be remeshed in parallel when memory permits.
The patches must join into one valid cumulative guide. They can overlap during
the final union. Separate processing cannot guarantee an open gap.

Moving a member moves its whole combined pass and starts its remeshing at
Automatic. Dissolving a pass preserves member remeshing assignments. Choosing
another processing mode removes just that member. Releasing a pass or deleting
a batch restores compatible standalone passes and dissolves incompatible ones.
Copying or importing an incomplete group leaves its copied members on Follow
Geometry. The original group is preserved.

When a pass moves into a scope that already has its name, only the incoming
pass gets a new name. For example, a second Pass 1 becomes Pass 2 if available.
A custom label such as Rib 12 becomes Rib 12 (2). The same rule applies when
a release or batch deletion restores standalone passes. Undo restores the
original name and membership together.

Turning off a mirror removes the remeshing assignment for that mirror hull
when it disappears. The original and other live hulls keep their groups.
Undo restores the assignment. Enabling the mirror again in a separate edit
starts it at Automatic. For a project saved with an assignment to a missing
hull, open **Batches → Remesh** and use **Clear missing
hull** before rebuilding.

## Surface settings

| Preset | Voxel pitch | Contour level | Intermediate vertices/cm² | Target edge |
| --- | ---: | ---: | ---: | ---: |
| General | 3.00 mm | 0.12 | 4.20 | 5.90 mm |
| Hands | 1.60 mm | 0.13 | 7.50 | 4.60 mm |
| Feet | 2.10 mm | 0.09 | 7.50 | 4.60 mm |

Reset restores the selected preset, including Gaussian standard deviation
0.9 cells, radius factor 2.3, 10 mesh iterations and relaxation 0.18.
The project controls remesh quality passes (1–3). The highest effective
density multiplier D on a contour multiplies its requested vertex count and
divides its target edge by √D. For example, Hands at 4× requests 30 vertices/cm²
and a 2.30 mm edge. Pitch and level stay unchanged. A batched root participates
in this rule. Initial root vertices applies to an ordinary root.

Intermediate batches use the motion threshold. Only a batch ending skeletal
construction runs 18 fixed frames. A failed contour or intersection check names
the batch. Inspect its membership, passes, pose and surface settings before
retrying. The [computation record](computation_history.md)
describes the measured cases and limits.

Projects with batch data require 0.5.4. Ordinary empty Limb fields remain
readable. Remove any active legacy Limb declarations in 0.5.3 before opening
those projects in 0.5.4.
