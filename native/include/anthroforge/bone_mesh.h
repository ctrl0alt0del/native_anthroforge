#pragma once
#include "api.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Preparation of a bone mesh for a graph SCP, on af_mesh handles. MCS needs one closed,
   edge- and vertex-manifold, consistently oriented, outward-facing piece (closed_manifold). */
typedef struct AfBoneMeshReport {
    /* Check of the result. */
    int64_t pieces, boundary_edges, nonmanifold_edges, nonmanifold_vertices;
    int64_t orientation_conflicts, degenerate; /* Degenerate: repeated corner or zero area. */
    double volume, area, diagonal; /* Signed volume, positive when facing outward. */
    int closed_manifold;
    /* What the operation changed. */
    int64_t welded, removed_degenerate, removed_duplicates, removed_unreferenced, flipped;
    int64_t holes_filled, holes_left, largest_hole; /* Hole sizes in boundary edges. */
} AfBoneMeshReport;

typedef struct AfBoneMeshRepair {
    double weld; /* Weld distance (grid cell), fraction of the bounding-box diagonal. */
    double hole; /* Largest filled hole perimeter, fraction of the diagonal. */
} AfBoneMeshRepair;

AF_API void af_bone_mesh_default_repair(AfBoneMeshRepair* settings);
AF_API int af_bone_mesh_check(uint64_t mesh,AfBoneMeshReport* report);
/* Welds vertices sharing a grid cell of distance x diagonal. Returns a new mesh. */
AF_API uint64_t af_bone_mesh_weld(uint64_t mesh,double distance,AfBoneMeshReport* report);
/* Pieces connected through shared vertices, largest area first: one label per triangle (may be
   NULL). Returns the piece count, or -1 with af_last_error. */
AF_API int64_t af_bone_mesh_pieces(uint64_t mesh,int64_t* labels);
AF_API uint64_t af_bone_mesh_piece(uint64_t mesh,int64_t piece);
/* The faces whose label equals label, from one label per mesh face (polygon, before
   triangulation), without the vertices they leave unreferenced. Returns a new mesh. */
AF_API uint64_t af_bone_mesh_faces(uint64_t mesh,const int64_t* labels,int64_t faces,int64_t label);
/* Weld, drop degenerate, duplicate and unreferenced elements, fill holes up to the perimeter
   limit with a centroid fan, orient each piece consistently and outward; report what changed and
   the check of the result. The input is unchanged. */
AF_API uint64_t af_bone_mesh_repair(uint64_t mesh,const AfBoneMeshRepair* settings,AfBoneMeshReport* report);
/* Quadric collapse to about target triangles (a copy when already at or below it), then check. */
AF_API uint64_t af_bone_mesh_reduce(uint64_t mesh,int64_t target,AfBoneMeshReport* report,uint64_t cancel);
/* Shape-stage surface: smooth passes of Taubin smoothing (lambda 0.5, mu -0.53), then quadric
   collapse to about faces triangles, then check. Returns a new mesh. */
AF_API uint64_t af_bone_mesh_surface(uint64_t mesh,int64_t faces,int smooth,AfBoneMeshReport* report,uint64_t cancel);
/* For each point, the nearest corner of the mesh triangle nearest it (count entries). */
AF_API int af_bone_mesh_nearest_vertices(uint64_t mesh,const double* points,int64_t count,int64_t* output);
#ifdef __cplusplus
}
#endif
