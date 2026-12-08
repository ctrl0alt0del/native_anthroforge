// Shape-stage surface (specification §6.2): Taubin smoothing with the prototype's factors, before
// the quadric reduction to the user's face count (bone_mesh_api.cpp).
#include "bone_mesh.hpp"
#include <algorithm>

namespace af::bone_mesh {
namespace {
using Neighbours=std::vector<std::vector<int>>;

Neighbours neighbours(const Soup& soup) {
    Neighbours result(soup.vertices.size());
    for(const Triangle& t:soup.triangles) for(size_t k=0;k<3;++k) {
        result[size_t(t[k])].push_back(t[(k+1)%3]);
        result[size_t(t[(k+1)%3])].push_back(t[k]);
    }
    for(auto& list:result) {
        std::sort(list.begin(),list.end());
        list.erase(std::unique(list.begin(),list.end()),list.end());
    }
    return result;
}

// Moves every vertex by factor toward the mean of its neighbours.
void pass(Soup& soup,const Neighbours& around,double factor) {
    const std::vector<Point> before=soup.vertices;
    for(size_t v=0;v<before.size();++v) {
        if(around[v].empty()) continue;
        Point mean{0,0,0};
        for(const int w:around[v]) for(size_t k=0;k<3;++k) mean[k]+=before[size_t(w)][k];
        for(size_t k=0;k<3;++k) soup.vertices[v][k]=before[v][k]+factor*(mean[k]/double(around[v].size())-before[v][k]);
    }
}
}

Soup taubin(const Soup& soup,int passes) {
    Soup result=soup;
    const Neighbours around=neighbours(soup);
    for(int i=0;i<passes;++i) {
        pass(result,around,0.5);
        pass(result,around,-0.53);
    }
    return result;
}
}
