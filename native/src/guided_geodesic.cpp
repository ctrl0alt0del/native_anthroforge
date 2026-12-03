#include "guided_path.hpp"
#include "anthroforge/guided_displacement.h"
#include <igl/exact_geodesic.h>
#include <igl/facet_components.h>
#include <igl/is_edge_manifold.h>
#include <igl/is_vertex_manifold.h>
#include <deque>
#include <mutex>
#include <unordered_map>
#include "guide_section_distance.hpp"

namespace af::guided {
namespace geo = igl::geodesic;
struct Component {
    std::vector<double> vertices;
    std::vector<unsigned> corners;
    std::vector<int> original;
    std::unordered_map<int,unsigned> local;
    std::unordered_map<int,unsigned> vertex_ids;
    geo::Mesh mesh;
    std::mutex field_mutex;
    std::unique_ptr<section::Samples> section_samples;
};

static unsigned vertex(Component& part,const Mesh& mesh,int source) {
    const auto [it,inserted]=part.vertex_ids.emplace(source,unsigned(part.vertex_ids.size()));
    if(inserted) {
        const double* xyz=mesh.vertices.data()+3*source;
        part.vertices.insert(part.vertices.end(),xyz,xyz+3);
    }
    return it->second;
}

static void collect(Component& part,const Mesh& mesh,const Eigen::VectorXi& ids,int id) {
    for(int f=0;f<mesh.triangles.rows();++f) {
        if(ids[f]!=id) continue;
        part.local.emplace(f,unsigned(part.original.size()));
        part.original.push_back(f);
        for(int j=0;j<3;++j) part.corners.push_back(vertex(part,mesh,mesh.triangles(f,j)));
    }
    part.mesh.initialize_mesh_data(part.vertices,part.corners);
}

static geo::SurfacePoint endpoint(Component& part,const Hit& hit) {
    auto& face=part.mesh.faces()[part.local.at(hit.triangle)];
    return geo::SurfacePoint(&face,hit.point.x(),hit.point.y(),hit.point.z(),geo::FACE);
}

static std::vector<unsigned> incident(geo::SurfacePoint& p) {
    auto* base=p.base_element();
    if(base->type()==geo::FACE) return {base->id()};
    std::vector<unsigned> faces;
    auto& adjacent=base->adjacent_faces();
    for(unsigned i=0;i<adjacent.size();++i) faces.push_back(adjacent[i]->id());
    std::sort(faces.begin(),faces.end());
    return faces;
}

static int span_face(Component& part,geo::SurfacePoint& start,geo::SurfacePoint& end) {
    const auto a=incident(start),b=incident(end);
    for(const auto face:a) if(std::binary_search(b.begin(),b.end(),face)) return part.original.at(face);
    throw std::runtime_error("Guide shortest-path segment has no common supporting triangle.");
}

static Segment ordered(Component& part,std::vector<geo::SurfacePoint>& path) {
    std::reverse(path.begin(),path.end());
    Segment result;
    for(size_t i=0;i<path.size();++i) {
        auto& p=path[i];
        const V3 position(p.x(),p.y(),p.z());
        const double tolerance=64.*std::numeric_limits<double>::epsilon()*std::max(1.,position.norm());
        if(i && (position-result.positions.back()).norm()<=tolerance) continue;
        result.positions.push_back(position);
        if(i) result.faces.push_back(span_face(part,path[i-1],p));
    }
    return result;
}

static Segment solve(Component& part,const Hit& first,const Hit& last) {
    std::vector<geo::SurfacePoint> sources{endpoint(part,first)},path;
    auto destination=endpoint(part,last);
    std::vector<geo::SurfacePoint> stops{destination};
    geo::GeodesicAlgorithmExact solver(&part.mesh);
    // MMP checks destinations only after the distance floor; infinity disables them.
    solver.propagate(sources,0.0,&stops);
    solver.trace_back(destination,path);
    if(path.size()<2) throw std::runtime_error("Guided segment has coincident or unreachable landmarks.");
    return ordered(part,path);
}

static void require_connected(const Eigen::VectorXi& ids,const std::vector<Hit>& hits) {
    const int component=ids[hits.front().triangle];
    for(size_t i=1;i<hits.size();++i) {
        if(ids[hits[i].triangle]!=component)
            throw std::runtime_error("Disconnected guide at landmark "+std::to_string(i+1)+".");
    }
}

static void require_surface(const Mesh& mesh) {
    Eigen::Matrix<bool,Eigen::Dynamic,1> manifold;
    if(!igl::is_edge_manifold(mesh.triangles)||!igl::is_vertex_manifold(mesh.triangles,manifold))
        throw std::runtime_error("A guided path requires a manifold guide surface.");
    for(const auto& face:mesh.triangles.rowwise()) {
        const V3 a=mesh.vertices.row(face[1])-mesh.vertices.row(face[0]);
        const V3 b=mesh.vertices.row(face[2])-mesh.vertices.row(face[0]);
        if(a.cross(b).squaredNorm()<=0) throw std::runtime_error("Degenerate guide triangle.");
    }
}

struct Accelerator {
    std::weak_ptr<Mesh> owner;
    std::once_flag initialization;
    std::unique_ptr<Surface> surface;
    Eigen::VectorXi ids;
    std::mutex mutex;
    std::unordered_map<int,std::shared_ptr<Component>> parts;
};

static std::shared_ptr<Accelerator> accelerator(const std::shared_ptr<Mesh>& mesh) {
    static std::mutex mutex;
    static std::deque<std::shared_ptr<Accelerator>> recent;
    std::lock_guard lock(mutex);
    for(auto& entry:recent) if(entry->owner.lock()==mesh) return entry;
    auto entry=std::make_shared<Accelerator>();
    entry->owner=mesh;
    recent.push_front(entry);
    if(recent.size()>2) recent.pop_back();
    return entry;
}

static void initialize(Accelerator& entry,const Mesh& mesh) {
    require_surface(mesh);
    igl::facet_components(mesh.triangles,entry.ids);
    entry.surface=std::make_unique<Surface>(mesh,M4::Identity());
}

static std::shared_ptr<Component> component(Accelerator& entry,const Mesh& mesh,int id) {
    std::lock_guard lock(entry.mutex);
    auto& stored=entry.parts[id];
    if(stored) return stored;
    auto part=std::make_shared<Component>();
    collect(*part,mesh,entry.ids,id);
    stored=part;
    return stored;
}

static std::vector<Hit> project(const Surface& surface,const M4& frame,const double* knots,int count) {
    std::vector<Hit> hits;
    hits.reserve(size_t(count));
    for(int i=0;i<count;++i) {
        auto hit=nearest(surface,point(frame,V3(knots+13*i)));
        if(hit.triangle<0) throw std::runtime_error("Cannot snap a landmark to the SCP guide.");
        hits.push_back(hit);
    }
    return hits;
}

static Segment join_previous(const Surface& surface,Component& part,const V3& a,const V3& b) {
    const auto first=nearest(surface,a),last=nearest(surface,b);
    const double tol=1e-9*(b-a).norm()+1e-13;
    if(first.distance>tol*tol||last.distance>tol*tol||
       !part.local.count(first.triangle)||!part.local.count(last.triangle)) return {};
    if(first.triangle==last.triangle) return {{first.point,last.point},{first.triangle}};
    return solve(part,first,last);
}

GuideTrace trace(const std::shared_ptr<Mesh>& mesh,const M4& frame,const double* knots,int size,bool closed,const Path* previous,uint64_t cancel) {
    auto entry=accelerator(mesh);
    std::call_once(entry->initialization,[&]{ initialize(*entry,*mesh); });
    const auto hits=project(*entry->surface,frame,knots,size);
    require_connected(entry->ids,hits);
    auto part=component(*entry,*mesh,entry->ids[hits.front().triangle]);
    GuideTrace result;
    const size_t count=hits.size()-size_t(!closed);
    Join join=[&](const V3& a,const V3& b){return join_previous(*entry->surface,*part,a,b);};
    for(size_t i=0;i<count;++i) {
        check_cancel(cancel);
        auto exact=solve(*part,hits[i],hits[(i+1)%hits.size()]);
        result.segments.push_back(prefer_history(std::move(exact),previous,int(i),frame,join,cancel));
    }
    return result;
}
}

int af_guide_section_coordinate(uint64_t handle,int axis,double shift,const double* xyz,double tol,double* output,uint64_t cancel) {
    try {
        if(!xyz || !output || axis<0 || axis>2 || !(tol>0)) throw std::runtime_error("Invalid guide section query.");
        af::check_cancel(cancel);
        const auto mesh=af::mesh(handle);
        auto entry=af::guided::accelerator(mesh);
        std::call_once(entry->initialization,[&]{ af::guided::initialize(*entry,*mesh); });
        const auto hit=af::nearest(*entry->surface,af::V3(xyz));
        auto part=af::guided::component(*entry,*mesh,entry->ids[hit.triangle]);
        const auto best=af::section::coordinate(part->mesh,af::guided::endpoint(*part,hit),axis,shift,tol);
        std::copy_n(best.point.data(),3,output);
        output[3]=best.distance;
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return -1; }
}

static void sampled_distance(af::guided::Component& part,af::Hit hit,int axis,double shift,double spacing,double& value) {
    std::lock_guard lock(part.field_mutex);
    auto& field=part.section_samples;
    if(!field || field->axis!=axis || field->shift!=shift || field->spacing!=spacing)
        field=std::make_unique<af::section::Samples>(part.mesh,axis,shift,spacing);
    auto point=af::guided::endpoint(part,hit);
    field->solver.best_source(point,value);
}

int af_guide_section_bounds(uint64_t handle,int axis,double shift,double spacing,const double* xyz,int n,double* distances,uint64_t cancel) {
    try {
        if(!xyz || !distances || axis<0 || axis>2 || !(spacing>0) || n<0) throw std::runtime_error("Invalid section samples.");
        auto mesh=af::mesh(handle);
        auto entry=af::guided::accelerator(mesh);
        std::call_once(entry->initialization,[&]{af::guided::initialize(*entry,*mesh);});
        for(int i=0;i<n;++i) {
            af::check_cancel(cancel);
            auto hit=af::nearest(*entry->surface,af::V3(xyz+3*i));
            auto part=af::guided::component(*entry,*mesh,entry->ids[hit.triangle]);
            sampled_distance(*part,hit,axis,shift,spacing,distances[i]);
        }
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return -1; }
}
