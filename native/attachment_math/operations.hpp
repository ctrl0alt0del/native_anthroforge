#pragma once
#include "vector.hpp"
namespace attachment {
// All identifiers address numerical buffers. No scene objects cross this boundary.
struct Data {
    double* matrices;
    const double* vertices;
    const int* sources;       // pose slot, vertex start, vertex count
    const double* transforms; // pre-instance and post-geometry matrices
    const int* pairs;         // result, source, seed, frame rule, flags
    const double* records;    // captured mathematical parameters, 28 doubles
    const int* pins;          // result, source, anchor slot
    const double* pin_records;
    const int* reductions;    // result, first contribution, count
    const double* rest;
    const int* inputs;        // point contribution pose slots
    const double* terms;      // weight and reference xyz per contribution
    int* status;             // 0 success, 1 failure, 2 blocked
};
struct Support { Vector position; Basis axes; };
enum PairFlags { FollowAxes = 1, SourceAffineOffset = 2 };
AF_MATH bool triangle(const Data& d, int source, const double* address,
                      const double* world, Vector* abc) {
    const int* surface = d.sources + 3 * source;
    for (int i = 0; i < 3; ++i) {
        const double index = address[i];
        if (index < 0 || index >= surface[2] || floor(index) != index) return false;
        abc[i] = point(world, read(d.vertices + 3 * (surface[1] + int(index))));
    }
    return true;
}
AF_MATH Vector weighted(const Vector* abc, const double* weights) {
    return add(add(mul(abc[0], weights[0]), mul(abc[1], weights[1])), mul(abc[2], weights[2]));
}
AF_MATH bool source_world(const Data& d, int source, double* owner, double* world) {
    const int slot = d.sources[3 * source];
    if (d.status[slot]) return false;
    const double* transforms = d.transforms + 32 * source;
    product(transforms, d.matrices + 16 * slot, owner);
    product(owner, transforms + 16, world);
    return true;
}
AF_MATH Basis smooth_axes(const Data& d, int source, const double* rec,
                          const double* world, const Vector* abc, Vector face) {
    const int* row = d.sources + 3 * source;
    const double* values = d.vertices + 3 * (row[1] + row[2]);
    Vector raw[3];
    for (int i = 0; i < 3; ++i) raw[i] = read(values + 3 * int(rec[i]));
    const Vector n = weighted(raw, rec + 3);
    Vector x = column(world, 0), y = column(world, 1), z = column(world, 2);
    Vector mapped = add(add(mul(cross(y,z),n.x),mul(cross(z,x),n.y)),mul(cross(x,y),n.z));
    Vector direction = norm(mapped) > 1e-8 ? mapped : face;
    Vector normal = mul(direction, 1 / norm(direction));
    Vector t = project(sub(abc[1], abc[0]), normal);
    if (norm(t) <= 1e-10) t = project(sub(abc[2], abc[0]), normal);
    return basis(mul(t, 1 / norm(t)), normal);
}
// EDGE (3) frames a material point by its triangle's first edge; SMOOTH_EDGE (5) by the
// harmonic normal. Milestone 3 removed HINT (1), FLOW (2) and EDGE_FLOW (4) with SCP surface
// attachment, and with them the flow triangle (record 6-11) and the hint (record 12).
AF_MATH bool surface_support(const Data& d, const int* op, const double* record,
                             const double* world, Support& out) {
    Vector abc[3];
    if (!triangle(d, op[1], record, world, abc)) return false;
    const Vector normal = cross(sub(abc[1], abc[0]), sub(abc[2], abc[0]));
    if (norm(normal) <= 1e-12) return false;
    out.position = weighted(abc, record + 3);
    out.axes = op[3] == 5 ? smooth_axes(d, op[1], record, world, abc, normal)
                          : basis(sub(abc[1], abc[0]), normal);
    return true;
}
AF_MATH bool affine_target(const Data& d, const int* op, const double* record,
                           const double* relative, Support& out) {
    const double* reference = d.transforms + 32 * op[1] + 16;
    double r[16];
    if (!rotation(reference, r) || !surface_support(d, op, record, reference, out)) return false;
    out.position = point(relative, add(out.position, apply(out.axes, read(record + 15))));
    const Vector t = transform(relative, out.axes.t);
    const Vector n = cross(t, transform(relative, out.axes.b));
    if (norm(n) <= 1e-12) return false;
    out.axes = basis(t, n);
    return true;
}
// A graph source publishes four points per control: its origin and the tips of its three scaled
// axes, in geometry space. record[0] names the control; record[15..17] is the joint point in
// that control's scaled axes, so the point carries the parent's section scale and pose.
AF_MATH bool graph_support(const Data& d, int source, const double* record,
                           const double* world, Support& out) {
    const int* row = d.sources + 3 * source;
    const double index = record[0];
    if (index < 0 || 4 * index + 4 > row[2] || floor(index) != index) return false;
    const double* frame = d.vertices + 3 * (row[1] + 4 * int(index));
    const Vector origin = point(world, read(frame));
    Vector axis[3];
    for (int i = 0; i < 3; ++i) axis[i] = sub(point(world, read(frame + 3 * i + 3)), origin);
    if (norm(cross(axis[0], axis[2])) <= 1e-12) return false;
    const Vector along = add(add(mul(axis[0], record[15]), mul(axis[1], record[16])),
                             mul(axis[2], record[17]));
    out = {add(origin, along), basis(axis[0], axis[2])};
    return true;
}
AF_MATH bool known_rule(int rule) { return rule == 0 || rule == 3 || rule == 5 || rule == 6; }
AF_MATH bool resolve(const Data& d, const int* op, const double* record, Support& out) {
    double owner[16], world[16], r[16];
    if (!known_rule(op[3])) return false;
    if (!source_world(d, op[1], owner, world) || !rotation(owner, r)) return false;
    if (op[3] == 6) return graph_support(d, op[1], record, world, out);
    if (op[4] & SourceAffineOffset) return affine_target(d, op, record, owner, out);
    if (op[3]) {
        if (!surface_support(d, op, record, world, out)) return false;
    } else {
        out = {column(owner, 3), basis(column(r, 0), column(r, 2))};
    }
    out.position = add(out.position, apply(out.axes, read(record + 15)));
    return true;
}
AF_MATH void follow(Basis axes, const double* record, Vector scale, double* out) {
    const Basis local = basis(read(record + 21), read(record + 24));
    set_column(out, 0, mul(apply(axes, {local.t.x, local.b.x, local.n.x}), scale.x));
    set_column(out, 1, mul(apply(axes, {local.t.y, local.b.y, local.n.y}), scale.y));
    set_column(out, 2, mul(apply(axes, {local.t.z, local.b.z, local.n.z}), scale.z));
}
AF_MATH bool place(const Data& d, const int* op, const double* record, double* out) {
    Support support;
    if (!resolve(d, op, record, support)) return false;
    if (op[4] & FollowAxes) follow(support.axes, record, scales(out), out);
    set_column(out, 3, sub(support.position, transform(out, read(record + 18))));
    return finite(out);
}
AF_MATH bool pin(const Data& d, const int* op, const double* record, double* out) {
    double owner[16], world[16];
    if (!source_world(d, op[1], owner, world)) return false;
    const Vector target = point(owner, read(record + 3));
    const Vector anchor = op[2] >= 0 ? column(d.matrices + 16 * op[2], 3) : read(record);
    const Vector position = sub(target, transform(out, anchor));
    if (norm(sub(position, column(out, 3))) > 1e-7) set_column(out, 3, position);
    return finite(out);
}
AF_MATH bool blocked(const Data& d, int dest, int source, int dependency) {
    if (d.status[d.sources[3 * source]] || (dependency >= 0 && d.status[dependency]))
        d.status[dest] = 2;
    return d.status[dest] != 0;
}
AF_MATH bool sum_point(const Data& d, const int* op, const double* record, Vector& target) {
    target = read(record);
    for (int i = op[1]; i < op[1] + op[2]; ++i) {
        const int slot = d.inputs[i];
        if (d.status[slot]) {
            d.status[op[0]] = 2;
            return false;
        }
        const double* term = d.terms + 4 * i;
        const Vector motion = sub(column(d.matrices + 16 * slot, 3), read(term + 1));
        target = add(target, mul(motion, term[0]));
    }
    return true;
}
AF_MATH void reduce_point(const Data& d, int row) {
    const int* op = d.reductions + 3 * row;
    const double* record = d.rest + 3 * row;
    if (d.status[op[0]]) return;
    Vector target;
    if (!sum_point(d, op, record, target)) return;
    double candidate[16];
    copy(d.matrices + 16 * op[0], candidate, 16);
    set_column(candidate, 3, target);
    if (finite(candidate)) copy(candidate, d.matrices + 16 * op[0], 16);
    else d.status[op[0]] = 1;
}
AF_MATH void resolve_pair(const Data& d, int row) {
    const int* pair = d.pairs + 5 * row;
    if (blocked(d, pair[0], pair[1], pair[2] == pair[0] ? -1 : pair[2])) return;
    double candidate[16]{1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1};
    if (pair[2] >= 0) copy(d.matrices + 16 * pair[2], candidate, 16);
    if (place(d, pair, d.records + 28 * row, candidate))
        copy(candidate, d.matrices + 16 * pair[0], 16);
    else d.status[pair[0]] = 1;
}
AF_MATH void resolve_pin(const Data& d, int row) {
    const int* op = d.pins + 3 * row;
    if (blocked(d, op[0], op[1], op[2])) return;
    double candidate[16];
    copy(d.matrices + 16 * op[0], candidate, 16);
    if (pin(d, op, d.pin_records + 6 * row, candidate)) copy(candidate, d.matrices + 16 * op[0], 16);
    else d.status[op[0]] = 1;
}
}
