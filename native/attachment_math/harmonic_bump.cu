#include "harmonic_clip.cuh"
struct Params {
    Inputs in;
    const V *plane, *origins, *normals;
    const double *limit;
    double *height;
    int count, triangles, leaves, gate;
};
struct Cone {
    Face f;
    V e[3], origin, normal;
    double limit;
};

DEV double support(V n, V lo, V hi) {
    V p = make_double3(n.x >= 0 ? hi.x : lo.x, n.y >= 0 ? hi.y : lo.y, n.z >= 0 ? hi.z : lo.z);
    return dot(n, p);
}
DEV bool relevant(const Cone &c, V lo, V hi) {
    if (lo.x > hi.x) return false;
    double w = dot(c.f.n, c.f.t.p[0]);
    if (support(c.f.n, lo, hi) < w - 1e-11 || -support(mul(c.f.n, -1), lo, hi) > w + c.limit + 1e-11)
        return false;
    for (int j = 0; j < 3; ++j)
        if (support(c.e[j], lo, hi) < dot(c.e[j], c.f.t.p[j]) - 1e-11) return false;
    return true;
}
DEV double elevation(const Params &p, const Cone &c, int b) {
    Tri t = p.in.after[b];
    V h = values(t, c.f.t.p[0], c.f.n);
    if (fmax(h.x, fmax(h.y, h.z)) <= 1e-12) return 0.;
    Poly q = initial();
    if (p.gate) q = clip(q, values(p.in.before[b], c.origin, mul(c.normal, -1)));
    for (int j = 0; j < 3 && q.n; ++j)
        q = clip(q, values(t, c.f.t.p[j], c.e[j]));
    if (!q.n) return 0.;
    double low = INFINITY;
    for (int j = 0; j < q.n; ++j)
        low = fmin(low, dot(q.w[j], h));
    if (low > c.limit + 1e-12) return 0.;
    return highest(q, h);
}
DEV int advance(int i) {
    while (i & 1)
        i >>= 1;
    return i ? i + 1 : 0;
}
DEV double leaf_height(const Params &p, const Cone &c, int node) {
    double height = 0.;
    int first = 8 * (node - p.leaves);
    for (int b = first; b < min(first + 8, p.triangles); ++b)
        height = fmax(height, elevation(p, c, b));
    return height;
}
DEV double query(const Params &p, const Cone &c) {
    int i = 1;
    double result = 0.;
    while (i) {
        if (relevant(c, p.in.lo[i], p.in.hi[i])) {
            if (i < p.leaves) {
                i *= 2;
                continue;
            }
            result = fmax(result, leaf_height(p, c, i));
        }
        i = advance(i);
    }
    return result;
}
__global__ void evaluate(Params p) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= p.count) return;
    Cone c{};
    c.f = load_face(p.in, i);
    c.limit = p.limit[i];
    c.origin = p.origins[i];
    c.normal = p.normals[i];
    for (int j = 0; j < 3; ++j)
        c.e[j] = p.plane[3 * i + j];
    p.height[i] = query(p, c);
}
extern "C" __declspec(dllexport) int af_guide_bump(Params p, cudaStream_t stream) {
    evaluate<<<(p.count + 63) / 64, 64, 0, stream>>>(p);
    return int(cudaGetLastError());
}
