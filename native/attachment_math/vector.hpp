#pragma once
#include <cmath>
#include <cfloat>
#ifdef __CUDACC__
#define AF_MATH __host__ __device__ inline
#else
#define AF_MATH inline
#endif
namespace attachment {
struct Vector { double x, y, z; };
AF_MATH Vector add(Vector a, Vector b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
AF_MATH Vector sub(Vector a, Vector b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
AF_MATH Vector mul(Vector a, double s) { return {a.x * s, a.y * s, a.z * s}; }
AF_MATH double dot(Vector a, Vector b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
AF_MATH double norm(Vector a) { return sqrt(dot(a, a)); }
AF_MATH Vector cross(Vector a, Vector b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
AF_MATH Vector read(const double* p) { return {p[0], p[1], p[2]}; }
AF_MATH Vector project(Vector a, Vector n) { return sub(a, mul(n, dot(a, n))); }
AF_MATH Vector unit(Vector a, Vector fallback) {
    if (norm(a) <= 1e-6) a = fallback;
    const double length = norm(a);
    return length <= 1e-12 ? Vector{1, 0, 0} : mul(a, 1 / length);
}
struct Basis { Vector t, b, n; };
AF_MATH Basis basis(Vector tangent, Vector normal) {
    Vector t = unit(tangent, {1, 0, 0});
    const Vector axis = fabs(t.z) <= 0.99 ? Vector{0, 0, 1} : Vector{0, 1, 0};
    const Vector n = unit(project(normal, t), project(axis, t));
    const Vector b = unit(cross(n, t), {0, 1, 0});
    return {unit(cross(b, n), {1, 0, 0}), b, n};
}
AF_MATH Vector apply(Basis b, Vector v) {
    return add(add(mul(b.t, v.x), mul(b.b, v.y)), mul(b.n, v.z));
}
AF_MATH Vector column(const double* m, int c) { return {m[c], m[4 + c], m[8 + c]}; }
AF_MATH Vector transform(const double* m, Vector v) {
    return add(add(mul(column(m, 0), v.x), mul(column(m, 1), v.y)), mul(column(m, 2), v.z));
}
AF_MATH Vector point(const double* m, Vector v) { return add(transform(m, v), column(m, 3)); }
AF_MATH void set_column(double* m, int c, Vector v) {
    m[c] = v.x;
    m[4 + c] = v.y;
    m[8 + c] = v.z;
}
AF_MATH void copy(const double* from, double* to, int count) {
    for (int i = 0; i < count; ++i) to[i] = from[i];
}
AF_MATH void product(const double* a, const double* b, double* out) {
    for (int row = 0; row < 4; ++row) {
        for (int col = 0; col < 4; ++col) {
            double value = 0;
            for (int k = 0; k < 4; ++k) value += a[4 * row + k] * b[4 * k + col];
            out[4 * row + col] = value;
        }
    }
}
AF_MATH Vector scales(const double* m) {
    const double sign = dot(column(m, 0), cross(column(m, 1), column(m, 2))) < 0 ? -1 : 1;
    return {sign * norm(column(m, 0)), sign * norm(column(m, 1)), sign * norm(column(m, 2))};
}
AF_MATH bool rotation(const double* m, double* r) {
    const Vector s = scales(m);
    if (fabs(s.x) < 1e-12 || fabs(s.y) < 1e-12 || fabs(s.z) < 1e-12) return false;
    copy(m, r, 16);
    set_column(r, 0, mul(column(m, 0), 1 / s.x));
    set_column(r, 1, mul(column(m, 1), 1 / s.y));
    set_column(r, 2, mul(column(m, 2), 1 / s.z));
    return true;
}
AF_MATH bool finite(const double* m) {
    for (int i = 0; i < 16; ++i) if (!(fabs(m[i]) <= DBL_MAX)) return false;
    return true;
}
}
