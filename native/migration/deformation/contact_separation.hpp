#pragma once
#include "contact_geometry.hpp"

namespace af_ad {
// A fixed axis with the same strict ordering at both ends separates every
// point of the two linearly moving triangles for the entire interval.
struct TrianglePair {
    P3 a[3], b[3];

    TrianglePair(const M& x, const I& faces, int i, int j) {
        for (int k = 0; k < 3; ++k) {
            a[k] = x.row(faces(i,k));
            b[k] = x.row(faces(j,k));
        }
    }

    int direction(const P3& axis, double margin) const {
        double u[3], v[3];
        for (int k = 0; k < 3; ++k) {
            u[k] = axis.dot(a[k]);
            v[k] = axis.dot(b[k]);
            if (!std::isfinite(u[k]) || !std::isfinite(v[k])) return 0;
        }
        auto left = std::minmax_element(u,u+3);
        auto right = std::minmax_element(v,v+3);
        if (*left.first - *right.second > margin) return 1;
        if (*right.first - *left.second > margin) return -1;
        return 0;
    }

    double magnitude() const {
        double bound = 1;
        for (int k = 0; k < 3; ++k) {
            bound = std::max(bound,a[k].cwiseAbs().maxCoeff());
            bound = std::max(bound,b[k].cwiseAbs().maxCoeff());
        }
        return bound;
    }
};

struct SweptSeparation {
    TrianglePair start, finish;
    double margin;

    SweptSeparation(const M& x, const M& y, const I& faces, int i, int j, double reach)
        : start(x,faces,i,j), finish(y,faces,i,j),
          margin(reach + 128 * std::numeric_limits<double>::epsilon() *
              std::max(start.magnitude(),finish.magnitude())) {}

    bool along(const P3& normal) const {
        double length = normal.norm();
        if (!(length > 1e-20) || !std::isfinite(length)) return false;
        P3 axis = normal / length;
        int order = start.direction(axis,margin);
        return order != 0 && order == finish.direction(axis,margin);
    }

    bool face(const P3* p) const {
        P3 normal = (p[1]-p[0]).cross(p[2]-p[0]);
        if (along(normal)) return true;
        for (int k = 0; k < 3; ++k)
            if (along(normal.cross(p[(k+1)%3]-p[k]))) return true;
        return false;
    }

    bool apart() const {
        if (along(P3::UnitX()) || along(P3::UnitY()) || along(P3::UnitZ())) return true;
        if (face(start.a) || face(start.b)) return true;
        for (int k = 0; k < 3; ++k) {
            P3 edge = start.a[(k+1)%3]-start.a[k];
            for (int m = 0; m < 3; ++m)
                if (along(edge.cross(start.b[(m+1)%3]-start.b[m]))) return true;
        }
        return false;
    }
};
}
