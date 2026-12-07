#pragma once
#include "api.h"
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
#ifdef __cplusplus
}
#endif
