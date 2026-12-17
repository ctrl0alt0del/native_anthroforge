// Blender 5.0.1 mesh_calc_edges.cc: ordered insertion in low-vertex hash partitions.
#include "blender_mesh.hpp"
#include <set>
#include <thread>
namespace af::blender_mesh {
static unsigned partitions(const Mesh& mesh) {
    if(mesh.offsets.size()<=1000) return 1;
    const auto threads=std::max(1u,std::min(8u,std::thread::hardware_concurrency()));
    unsigned count=1; while(count*2<=threads) count*=2; return count;
}
using Edge=std::array<int,2>;
struct Bucket {
    std::set<std::pair<int,int>> seen;
    std::vector<Edge> edges;
};

static void insert_face(const Mesh& mesh,size_t face,std::vector<Bucket>& buckets) {
    const auto first=mesh.offsets[face-1],end=mesh.offsets[face];
    for(auto i=first;i<end;++i) {
        const int a=int(mesh.corners[i==first?end-1:i-1]),b=int(mesh.corners[i]);
        const auto edge=std::minmax(a,b);
        auto& bucket=buckets[unsigned(edge.first)&(buckets.size()-1)];
        if(bucket.seen.insert(edge).second) bucket.edges.push_back({edge.first,edge.second});
    }
}

static std::vector<Edge> ordered(std::vector<Bucket>& buckets,uint64_t cancel) {
    size_t count=0;
    for(const auto& bucket:buckets) count+=bucket.edges.size();
    std::vector<Edge> result;
    result.reserve(count);
    for(auto& bucket:buckets) {
        check_cancel(cancel);
        result.insert(result.end(),bucket.edges.begin(),bucket.edges.end());
    }
    return result;
}

std::vector<Edge> edge_order(const Mesh& source,uint64_t cancel) {
    if(!source.ordered_edges.empty()) return source.ordered_edges;
    std::vector<Bucket> buckets(partitions(source));
    for(size_t face=1;face<source.offsets.size();++face) {
        if(face%4096==0) check_cancel(cancel);
        insert_face(source,face,buckets);
    }
    return ordered(buckets,cancel);
}
}
