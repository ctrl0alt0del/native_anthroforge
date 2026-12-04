#pragma once
#include "api.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Local-space open segments. Optional vertex IDs exclude incident mesh triangles. */
AF_API int af_mesh_segment_obstructions(uint64_t mesh, int count, const double* starts,
    const double* ends, const int* excluded_vertices, int* blocked, uint64_t cancel);
#ifdef __cplusplus
}
#endif
