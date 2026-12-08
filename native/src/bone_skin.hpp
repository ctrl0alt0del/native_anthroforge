#pragma once
// Graph skinning of a graph SCP surface: each point is anchored at the nearest point of its home
// branch and follows the deformed centreline there; the turns and section scales applied to its
// offset from the anchor blend over skeleton samples by Gaussian weights of graph-geodesic distance. Controls
// carry displacement, rotation and cross-section scales, interpolated along branches with
// smoothstep; displacement adds finite-difference slopes (cubic Hermite), so linear motion stays
// linear. Frames use the minimal rotation of the rest tangent (no twist). Ported from the 0.5.0
// prototype; rotation, width, thickness and the slopes extend it. Width and thickness act along the
// principal axes of each control's own surface points in its cross-section plane (the node frame).
// FK rotation turns a control and everything downstream of it, away from the bone's FK root.
#include "bone_graph.hpp"

namespace af::bone_skin {
using bone_graph::Point;
using Matrix=std::array<Point,3>; // Rows.

struct Binding {
    std::vector<int> anchor_branch;
    std::vector<double> anchor_arc;
    std::vector<int> offsets; // Points + 1, into samples and weights.
    std::vector<int> samples; // Global sample index: branch-major, in branch order.
    std::vector<double> weights; // Normalized per point.
    std::vector<Point> width_axis; // Per global sample: rest width direction, normal to the tangent.
    std::vector<Matrix> control_axes; // Per control: rest tangent, width axis, thickness axis.
};

struct ControlValue {
    Point displacement{0,0,0};
    Point rotation{0,0,0}; // Rotation vector (axis times angle in radians), world space.
    double scale=1,width=1,thickness=1; // Uniform scale multiplies width and thickness.
};

struct Frame { // Per global sample.
    Point rest{},current{},tangent{};
    Matrix rotation{};
    double width=1,thickness=1; // Effective factors, uniform scale included.
};

struct Span { // Branch-control entries around an arc: smoothstep weight, linear parameter, segment length.
    size_t lo=0,hi=0;
    double u=0,t=0,h=0;
};
Span span(const bone_graph::Branch& b,double s);
Point unit(const Point& v);
Point deformed_tangent(const Frame* branch,size_t n,size_t k); // Of sample k of a branch's n frames.

// Node frames from the bound points and their anchors; called by bind.
void cross_sections(const bone_graph::Skeleton& s,const std::vector<double>& points,Binding& binding);

// points: packed XYZ; source: the working-mesh vertex nearest each point (owner lookup).
Binding bind(const bone_graph::Skeleton& s,const std::vector<double>& points,const std::vector<int>& source,double blend);
std::vector<Frame> frames(const bone_graph::Skeleton& s,const std::vector<ControlValue>& controls);
// A point's anchor on its home branch, at rest and deformed by the control displacement
// interpolated there.
struct Anchor { Point rest{},current{}; };
std::vector<Anchor> anchors(const bone_graph::Skeleton& s,const std::vector<ControlValue>& values,const Binding& binding);
// Each point follows its anchor exactly; its offset from the anchor is scaled and turned by the
// frames of the samples near it, blended by the binding weights. The displacement is already
// smooth along a branch, so the surface at a control moves with it however far the control goes,
// and bends turn the surface about the centreline instead of swinging it about distant samples.
void deform(const std::vector<Frame>& frames,const Binding& binding,const std::vector<double>& points,
    const std::vector<Anchor>& anchors,double* output);

// FK root: the control whose farthest control along the graph is nearest; ties go to the control
// carrying more surface, then to the lower id.
int fk_root(const bone_graph::Skeleton& s);
std::vector<char> in_loop(const bone_graph::Skeleton& s); // Per control: on a cycle, so no FK.
// FK edit: turns the control and its downstream controls rigidly by rotation (a world rotation
// vector) about the deformed control, as plain control values.
std::vector<ControlValue> fk_rotate(const bone_graph::Skeleton& s,const std::vector<ControlValue>& values,
    int control,int root,const Point& rotation);
}
