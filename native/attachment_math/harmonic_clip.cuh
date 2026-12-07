#pragma once
#include <cmath>
#include <cuda_runtime.h>
using V = double3;
using I = int3;
#define DEV __device__ __forceinline__
DEV V add(V a, V b) { return make_double3(a.x + b.x, a.y + b.y, a.z + b.z); }
DEV V sub(V a, V b) { return make_double3(a.x - b.x, a.y - b.y, a.z - b.z); }
DEV V mul(V a, double t) { return make_double3(a.x * t, a.y * t, a.z * t); }
DEV double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
DEV V cross(V a, V b) {
    return make_double3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
}
DEV double norm(V v) { return sqrt(dot(v, v)); }
DEV V unit(V v) {
    double n = norm(v);
    return n > 0 ? mul(v, 1 / n) : make_double3(0, 0, 0);
}
struct Tri {
    V p[3];
};
struct Poly {
    V w[9];
    int n;
};
struct Face {
    Tri t;
    V n;
};
struct Inputs {
    const V *x;
    const I *guide;
    const Tri *before, *after;
    const V *lo, *hi;
};
DEV V values(const Tri &t, V origin, V n) {
    return make_double3(dot(sub(t.p[0], origin), n), dot(sub(t.p[1], origin), n),
                        dot(sub(t.p[2], origin), n));
}
DEV Poly initial() {
    Poly p{};
    p.n = 3;
    p.w[0].x = 1;
    p.w[1].y = 1;
    p.w[2].z = 1;
    return p;
}
DEV Poly clip(const Poly &p, V line) {
    Poly q{};
    if (!p.n) return q;
    V a = p.w[p.n - 1];
    double da = dot(a, line);
    for (int i = 0; i < p.n; ++i) {
        V b = p.w[i];
        double db = dot(b, line);
        if ((da < 0 && db > 0) || (da > 0 && db < 0)) q.w[q.n++] = add(a, mul(sub(b, a), da / (da - db)));
        if (db >= 0) q.w[q.n++] = b;
        a = b;
        da = db;
    }
    return q;
}
DEV double highest(const Poly &p, V depths) {
    double depth = 0.;
    for (int i = 0; i < p.n; ++i) depth = fmax(depth, dot(depths, p.w[i]));
    return depth;
}
DEV Face load_face(Inputs data, int i) {
    I t = data.guide[i];
    Face f{};
    f.t = {{data.x[t.x], data.x[t.y], data.x[t.z]}};
    V a = f.t.p[0], b = f.t.p[1], c = f.t.p[2];
    f.n = unit(cross(sub(b, a), sub(c, a)));
    return f;
}
