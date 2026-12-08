#pragma once
#include "api.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Graph stage of a graph SCP. Raw node ids index the raw skeleton graph; rules refer to them. */
typedef struct AfBoneGraphRules {
    int rank; /* 0: end-branch length over base thickness; 1: percent of the surface it carries. */
    double tidy; /* Merge junctions joined by a chain shorter than tidy x thickness. */
    double step; /* Branch sample spacing, fraction of the bounding-box diagonal. */
    int smooth; /* Polyline smoothing passes. */
    double control_spacing; /* Mid-branch handle spacing, fraction of the diagonal. */
    const int64_t* protect; int64_t protect_count; /* Pinned (restored) raw nodes. */
    const int64_t* suppress; int64_t suppress_count; /* Removed raw nodes. */
    const int64_t* collapse; int64_t collapse_count; /* Raw nodes of merged junction chains. */
    /* Slid handles: per slide, the raw edge the handle sits on and the raw edge of the even
       position it left, as node ids (a, b, home a, home b), and the fractions along them from a
       (t, home t). Slides whose edges are not on one branch at this detail level have no effect. */
    const int64_t* slide_nodes; const double* slide_t; int64_t slide_count;
} AfBoneGraphRules;

typedef struct AfBoneGraphInput { /* A raw skeleton graph and the mesh it was extracted from. */
    const double* nodes; int64_t node_count;
    const int64_t* edges; int64_t edge_count;
    const int64_t* offsets; const int64_t* correspondence; /* As af_skeleton_copy writes them. */
    const double* vertices; int64_t vertex_count;
    const int64_t* triangles; int64_t triangle_count;
} AfBoneGraphInput;

/* Outputs of af_bone_graph_copy; every pointer may be NULL. B branches, S samples, P path
   entries, K keys, C controls, E branch-control entries, V mesh vertices (af_bone_graph_sizes). */
typedef struct AfBoneGraphArrays {
    int64_t* branch_keys; /* B x 2: key at arc 0, key at the far end. */
    int64_t* branch_kind; /* B: 0 end branch, 1 internal, 2 loop. */
    double* branch_length; /* B */
    double* branch_importance; /* B x 2: length over thickness, percent of surface (end branches). */
    int64_t* sample_offsets; double* samples; double* arc; double* tangents; /* B + 1; S x 3; S; S x 3 */
    int64_t* path_offsets; int64_t* paths; double* path_arc; /* B + 1; P raw node ids; P arc lengths (ends 0 and length). */
    int64_t* key_nodes; double* key_points; int64_t* key_degree; /* K; K x 3; K */
    double* control_points; int64_t* control_kind; int64_t* control_owner; /* C x 3; C (0 end, 1 junction, 2 mid); C key or branch */
    int64_t* control_offsets; double* control_arc; int64_t* control_ids; /* B + 1; E; E */
    int64_t* vertex_nodes; /* V: raw node owning each mesh vertex, -1 if none. */
} AfBoneGraphArrays;

AF_API void af_bone_graph_default_rules(AfBoneGraphRules* rules);
/* Returns a prepared graph handle, or 0 with af_last_error. */
AF_API uint64_t af_bone_graph_prepare(const AfBoneGraphInput* input);
/* Graph mirroring: a new prepared graph made of the source side (side +1: along the normal, -1:
   the other side) and the midline, with a reflected twin for every source node. Kept nodes keep
   their raw ids; twins and plane-crossing midline nodes get new ids. Far-side vertices go to the
   nearest remaining node. Pruning, restore, delete and merge then act on twin pairs. plane: a
   point, then a normal. Returns a prepared graph handle, or 0 with af_last_error. */
AF_API uint64_t af_bone_graph_mirror(uint64_t prepared,const double* plane,int side);
/* Raw node count of a prepared graph; with twins (NULL allowed) receiving each node's twin:
   itself on the midline, -1 for removed nodes and on graphs that are not mirrored. */
AF_API int64_t af_bone_graph_twins(uint64_t prepared,int64_t* twins);
/* Each control's twin in a built mirrored graph (C entries): itself on the midline. Fails on a
   graph that is not mirrored. */
AF_API int af_bone_graph_control_twins(uint64_t built,int64_t* twins);
/* Raw node owning each mesh vertex after preparation (V entries), for pinning by surface. */
AF_API int af_bone_graph_vertex_nodes(uint64_t prepared,int64_t* output);
/* Pruning sequence: summary = start, forced, max, min branch counts and the step count.
   scores and branches receive up to capacity steps. */
AF_API int af_bone_graph_order(uint64_t prepared,const AfBoneGraphRules* rules,int64_t* summary,
    double* scores,int64_t* branches,int64_t capacity);
/* Removes end branches scoring below threshold, then tidies junctions. Returns a built graph. */
AF_API uint64_t af_bone_graph_build(uint64_t prepared,double threshold,const AfBoneGraphRules* rules);
/* The slide that puts control (a mid-branch handle of the graph built at threshold under rules) at
   the point of its branch nearest target, kept between its neighbours. replaced receives the index
   of the slide in rules it replaces, or -1; nodes (4) and t (2) the slide as AfBoneGraphRules
   stores one. Junctions and ends are rejected. */
AF_API int af_bone_graph_slide(uint64_t prepared,double threshold,const AfBoneGraphRules* rules,
    int64_t control,const double* target,int64_t* replaced,int64_t* nodes,double* t);
/* Sizes of a built graph: B, K, C, S, P, E, V. */
AF_API int af_bone_graph_sizes(uint64_t built,int64_t* sizes);
AF_API int af_bone_graph_copy(uint64_t built,const AfBoneGraphArrays* output);
/* A built graph from the arrays af_bone_graph_copy wrote, so a saved graph opens without being
   rebuilt. sizes: B, K, C, S, P, E, V as af_bone_graph_sizes gives them. Every array is required
   except key_degree (checked when given). control_twins: C entries, or NULL for a graph that is
   not mirrored. Only the vertex and triangle fields of mesh (the working mesh) are read. Returns
   a built graph handle, or 0 with af_last_error. */
AF_API uint64_t af_bone_graph_restore(const AfBoneGraphArrays* arrays,const int64_t* sizes,
    const int64_t* control_twins,const AfBoneGraphInput* mesh);
AF_API void af_bone_graph_release(uint64_t handle);
#ifdef __cplusplus
}
#endif
