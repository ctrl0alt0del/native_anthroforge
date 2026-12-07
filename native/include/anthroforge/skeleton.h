#pragma once
#include "api.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Mean Curvature Skeleton settings; weights follow Tagliasacchi et al. 2012. */
typedef struct AfSkeletonSettings {
    double laplacian_weight; /* Smoothing (wL). */
    double velocity_weight; /* Resistance to motion (wH). */
    double medial_weight; /* Attraction to medial poles (wM); 0 disables it. */
    double fixed_weight; /* Velocity weight of vertices frozen as degenerate. */
    double min_edge_fraction; /* Collapse threshold, fraction of the bounding-box diagonal. */
    double max_angle_degrees; /* Split edges opposite larger angles. */
    double area_tolerance; /* Stop when the relative area change falls below this. */
    int max_iterations;
    double cotangent_limit;
} AfSkeletonSettings;

AF_API uint32_t af_skeleton_version(void);
AF_API void af_skeleton_default_settings(AfSkeletonSettings* settings);
/* Closed, consistently outward-oriented triangle mesh: packed XYZ doubles and packed
   vertex indices. Returns an owned raw graph, or 0 with af_last_error. NULL settings
   selects the defaults. Deterministic for a given input. */
AF_API uint64_t af_skeleton_extract(const double* vertices,int64_t vertex_count,
    const int64_t* triangles,int64_t triangle_count,const AfSkeletonSettings* settings,uint64_t cancel);
/* Sizes: nodes, edges, correspondence entries, flow iterations. */
AF_API int af_skeleton_sizes(uint64_t graph,int64_t* sizes);
/* Nodes as XYZ; edges as node pairs; correspondence as node offsets (nodes + 1) into input
   vertex indices; statistics: final area ratio. Any output pointer may be NULL. */
AF_API int af_skeleton_copy(uint64_t graph,double* nodes,int64_t* edges,int64_t* offsets,
    int64_t* correspondence,double* statistics);
AF_API void af_skeleton_release(uint64_t graph);
#ifdef __cplusplus
}
#endif
