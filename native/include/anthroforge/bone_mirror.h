#pragma once
#include "api.h"
#include "bone_mesh.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Mirror plane of a bone mesh (an af_mesh handle). A plane is six doubles: a point on it, then
   its unit normal. */
typedef struct AfBoneMirrorResidual {
    /* Area-weighted RMS distance from reflected vertices to the surface, in mesh units: over all
       vertices, and over those on the positive side (along the normal, plane included) and on
       the negative side. */
    double rms, positive, negative;
} AfBoneMirrorResidual;

/* Fits the plane: the three principal planes refined by matching reflected vertices to the
   surface, keeping the lowest residual. The normal's largest component is positive and the
   point is the projection of the area centroid. Returns 0, or 1 with af_last_error. */
AF_API int af_bone_mirror_fit(uint64_t mesh,double* plane,AfBoneMirrorResidual* residual);
/* Residual of a given plane; its normal must be non-zero and is normalized. */
AF_API int af_bone_mirror_residual(uint64_t mesh,const double* plane,AfBoneMirrorResidual* residual);
/* Mirror half: the source side (side +1: along the normal, -1: the other side) cut at the plane,
   joined to its reflection with flipped winding and welded along the plane. The report checks
   the result and counts the welded seam vertices and the faces dropped on the plane. Returns a
   new mesh, or 0 with af_last_error. */
AF_API uint64_t af_bone_mirror_half(uint64_t mesh,const double* plane,int side,AfBoneMeshReport* report,uint64_t cancel);
#ifdef __cplusplus
}
#endif
