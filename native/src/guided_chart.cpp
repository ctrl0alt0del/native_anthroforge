// SPDX-License-Identifier: GPL-3.0-or-later
#include "anthroforge/guided_displacement.h"
#include "guided_query.hpp"
#include "guided_chart.hpp"
#include "guided_rectangle.hpp"
#include "material_domain.hpp"
#include "mesh_quality.hpp"
#include <numeric>

namespace af::guided {
static std::shared_ptr<Mesh> fit_chart(const Mesh& footprint,const Mesh& chart,uint64_t cancel) {
    const Query region(footprint);
    Vertices points(chart.vertices.rows(),3);
    for(int i=0;i<points.rows();++i) {
        check_cancel(cancel);
        points.row(i)=region.closest(chart.vertices.row(i)).point;
    }
    auto fit=deform_mesh(chart,points,cancel);
    quality::validate(chart,*fit,cancel);
    return fit;
}

static V3 weights(const Query& chart,const Hit& hit) {
    const auto corners=chart.triangles.row(hit.triangle);
    const V3 values=barycentric(hit.point,chart.vertices.row(corners[0]),
                                 chart.vertices.row(corners[1]),chart.vertices.row(corners[2]));
    if(!values.allFinite()||values.minCoeff()<-1e-7)
        throw std::runtime_error("Ambiguous footprint on the guided material chart.");
    const V3 clamped=values.cwiseMax(0.);
    return clamped/clamped.sum();
}

std::map<int64_t,double> footprint_location(const Query& patch,const V3& position) {
    const auto hit=patch.closest(position);
    const auto corners=patch.triangles.row(hit.triangle);
    const V3 bary=weights(patch,hit);
    std::map<int64_t,double> result;
    for(int j=0;j<3;++j) if(bary[j]>0) result[corners[j]]=bary[j];
    return result;
}

static void address(TissueDomain& map,const Query& chart,const V3& position) {
    const auto hit=chart.closest(position);
    const auto corners=chart.triangles.row(hit.triangle);
    const V3 bary=weights(chart,hit);
    for(int j=0;j<3;++j) {
        map.indices.push_back(corners[j]);
        map.weights.push_back(bary[j]);
    }
    map.offsets.push_back(int64_t(map.indices.size()));
}

static Mesh parameter_mesh(Vertices uv,const Triangles& triangles) {
    Mesh result; result.vertices=std::move(uv); result.triangles.resize(triangles.rows(),3);
    int count=0; double orientation=0.;
    for(const auto& t:triangles.rowwise()) {
        const V3 a=result.vertices.row(t[1])-result.vertices.row(t[0]);
        const V3 b=result.vertices.row(t[2])-result.vertices.row(t[0]);
        const double area=a.cross(b).z();
        if(std::abs(area)<1e-16) continue;
        if(orientation*area<0 && std::abs(area)>1e-12) throw std::runtime_error("Overlapping material regions in the guided chart.");
        if(std::abs(area)>1e-12) orientation=area;
        result.triangles.row(count++)=t;
    }
    result.triangles.conservativeResize(count,3);
    return result;
}

static Vertices on_footprint(const Mesh& base,const Mesh& parameter,const Vertices& stations,uint64_t cancel) {
    const Query lookup(parameter);
    Vertices points(stations.rows(),3);
    for(int i=0;i<points.rows();++i) {
        check_cancel(cancel);
        const auto hit=lookup.closest(stations.row(i));
        if(hit.distance>1e-14) throw std::runtime_error("A material grid station lies outside the guided chart.");
        const auto tri=parameter.triangles.row(hit.triangle);
        const auto bary=weights(lookup,hit);
        points.row(i)=bary[0]*base.vertices.row(tri[0])+bary[1]*base.vertices.row(tri[1])+bary[2]*base.vertices.row(tri[2]);
    }
    return points;
}

static void assign_parts(TissueDomain& map,const Mesh& base,const Mesh& chart,const Query& lookup,uint64_t cancel) {
    const auto grids=material_grids(chart);
    std::vector<int> ends;
    for(const auto& g:grids) ends.push_back((ends.empty()?0:ends.back())+(g.rows-int(!g.closed_v))*(g.columns-int(!g.closed_u)));
    if(ends.empty()||ends.back()!=int(chart.offsets.size())-1) throw std::runtime_error("Invalid guided chart parts.");
    for(int f=0;f<base.triangles.rows();++f) {
        check_cancel(cancel);
        const auto t=base.triangles.row(f);
        const V3 center=(base.vertices.row(t[0])+base.vertices.row(t[1])+base.vertices.row(t[2]))/3.;
        const auto cell=chart.polygons.at(size_t(lookup.closest(center).triangle));
        map.parts.at(size_t(base.polygons.at(f)))=std::upper_bound(ends.begin(),ends.end(),cell)-ends.begin();
    }
}

static std::shared_ptr<Mesh> bound(const Mesh& base,const Mesh& chart,const Mesh& address_space,const Vertices& positions,uint64_t cancel) {
    const Query lookup(address_space);
    auto result=deform_mesh(base,base.vertices,cancel);
    auto& map=result->tissue;
    map=tissue_identity(4,base.vertices.rows(),int64_t(base.offsets.size())-1);
    map.source_count=chart.vertices.rows();
    map.indices.clear(); map.weights.clear(); map.offsets={0};
    for(const auto& point:positions.rowwise()) {
        check_cancel(cancel);
        address(map,lookup,point);
    }
    if(material_grids(chart).size()>1) assign_parts(map,base,chart,lookup,cancel);
    tissue_validate(map,base.vertices.rows(),int64_t(base.offsets.size())-1);
    return result;
}

using Capture=std::pair<std::shared_ptr<Mesh>,std::shared_ptr<Mesh>>;
static Capture capture_chart(const Mesh& base,const Mesh& chart,uint64_t cancel) {
    const auto grids=material_grids(chart);
    if(grids.size()!=1||grids[0].closed_u||grids[0].closed_v) {
        auto fitted=fit_chart(base,chart,cancel);
        return {bound(base,*fitted,*fitted,base.vertices,cancel),fitted};
    }
    const Vertices uv=rectangle_coordinates(base,chart,grids[0],cancel);
    const auto patch=parameter_mesh(uv,base.triangles);
    const auto stations=parameter_mesh(grid_coordinates(chart,grids[0]),chart.triangles);
    auto fit=deform_mesh(chart,on_footprint(base,patch,stations.vertices,cancel),cancel);
    quality::validate_tissue(chart,*fit,cancel);
    return {bound(base,*fit,stations,uv,cancel),fit};
}

Vertices sample_field(const Mesh& base,const Vertices& values,uint64_t cancel) {
    const auto& map=base.tissue;
    if(map.kind!=4||map.source_count!=values.rows())
        throw std::runtime_error("The profiled side does not match its captured material chart.");
    Vertices points=Vertices::Zero(base.vertices.rows(),3);
    for(int i=0;i<points.rows();++i) {
        check_cancel(cancel);
        for(auto j=map.offsets.at(i);j<map.offsets.at(i+1);++j)
            points.row(i)+=map.weights.at(j)*values.row(map.indices.at(j));
    }
    return points;
}

static std::shared_ptr<Mesh> transfer(const Mesh& base,const Mesh& chart,const Mesh& side,uint64_t cancel) {
    if(side.corners!=chart.corners||side.vertices.rows()!=chart.vertices.rows()||side.tissue.kind!=4)
        throw std::runtime_error("The profiled side changed its chart topology.");
    const Vertices positions=base.vertices+sample_field(base,side.vertices-chart.vertices,cancel);
    auto result=deform_mesh(base,positions,cancel);
    result->tissue=tissue_identity(4,base.vertices.rows(),int64_t(base.offsets.size())-1);
    result->tissue.parts=base.tissue.parts;
    quality::validate_tissue(base,*result,cancel);
    return result;
}
}

uint64_t af_guided_chart_capture(uint64_t footprint,uint64_t chart,uint64_t* fitted,uint64_t cancel) {
    try {
        if(!fitted) throw std::runtime_error("Missing guided chart output.");
        auto [base,grid]=af::guided::capture_chart(*af::mesh(footprint),*af::mesh(chart),cancel);
        *fitted=af::retain(grid);
        return af::retain(base);
    } catch(const std::exception& error) {af::set_error(error.what());return 0;}
}
uint64_t af_guided_chart_transfer(uint64_t footprint,uint64_t chart,uint64_t side,uint64_t cancel) {
    try {return af::retain(af::guided::transfer(*af::mesh(footprint),*af::mesh(chart),*af::mesh(side),cancel));}
    catch(const std::exception& error) {af::set_error(error.what());return 0;}
}
