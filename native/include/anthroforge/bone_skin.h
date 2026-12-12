#pragma once
#include "api.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Binds surface points (packed XYZ) to a built bone graph. source gives, per point, the
   working-mesh vertex it came from, which selects its home branch. blend is the Gaussian
   width as a fraction of the bounding-box diagonal (prototype default 0.035). */
AF_API uint64_t af_bone_skin_bind(uint64_t built,const double* points,int64_t count,
    const int64_t* source,double blend);
/* Surface variant. Copies outward-oriented triangle indices and protects interior graph
   controls on translation. Point-only consumers continue to use af_bone_skin_bind. */
AF_API uint64_t af_bone_skin_bind_surface(uint64_t built,const double* points,int64_t count,
    const int64_t* source,double blend,const int64_t* triangles,int64_t face_count);
/* Sizes: points, weight entries. */
AF_API int af_bone_skin_sizes(uint64_t binding,int64_t* sizes);
/* Anchors (branch, arc) per point and the weights in compressed rows; any pointer may be NULL. */
AF_API int af_bone_skin_copy(uint64_t binding,int64_t* anchor_branch,double* anchor_arc,
    int64_t* offsets,int64_t* samples,double* weights);
/* Node frame per graph control, 9 doubles: rest tangent, width axis, thickness axis. Width is the
   major principal axis of the control's own bound points in its cross-section plane. */
AF_API int af_bone_skin_axes(uint64_t binding,double* output);
/* controls: 9 doubles per graph control: displacement dx, dy, dz; rotation vector rx, ry, rz
   (axis times radians, world space, about the deformed control); uniform scale; width and
   thickness factors along the node frame. Scales must be positive. output: packed XYZ. */
AF_API int af_bone_skin_deform(uint64_t binding,const double* controls,int64_t control_count,double* output);
AF_API void af_bone_skin_release(uint64_t binding);
/* Graph frames on a built graph for control values (rows as af_bone_skin_deform): 17 doubles per
   global sample, in samples order: rest point, deformed point, rotation from rest to deformed
   (3x3, rows), effective width and thickness factors. */
AF_API int af_bone_skin_frames(uint64_t built,const double* controls,int64_t control_count,double* output);
/* FK on a built graph. The default root is the control at the graph centre: its farthest control
   along the graph is nearest; ties go to the control carrying more surface, then the lower id. */
AF_API int af_bone_skin_fk_root(uint64_t built,int64_t* root);
/* Per control: 1 where it lies on a loop of the graph, so FK rotation is unavailable. */
AF_API int af_bone_skin_in_loop(uint64_t built,uint8_t* output);
/* FK edit of control values (rows as af_bone_skin_deform): turns the control and every control
   downstream of it, away from root, rigidly by rotation (world rotation vector, radians) about the
   deformed control. output receives the new rows and may alias controls. */
AF_API int af_bone_skin_fk_rotate(uint64_t built,const double* controls,int64_t control_count,
    int64_t control,int64_t root,const double* rotation,double* output);
#ifdef __cplusplus
}
#endif
