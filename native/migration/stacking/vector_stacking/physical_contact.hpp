#pragma once
namespace af_stack_vector {
using Crossings=std::set<std::pair<int,int>>;
struct Crossing:std::runtime_error {
    uint64_t provider;
    Crossings faces;
    Crossing(uint64_t id,Crossings hits):std::runtime_error("STACK_VECTOR_PROVIDER_INTERSECTION on covering face "+
        std::to_string(hits.begin()->first)+" and provider face "+std::to_string(hits.begin()->second)),
        provider(id),faces(std::move(hits)) {}
};

static void require_separated(const Side& side,const std::vector<Vec>& final,const std::vector<Provider>& providers,std::atomic<bool>& cancel) {
    const auto surface=surface_copy(side,final);
    for(const auto& provider:providers) {
        const auto other=surface_copy(provider.side,provider.side.own);
        auto hits=intersections(surface,other,false,cancel);
        if(hits.empty())continue;
        if(!provider.material)throw std::runtime_error("STACK_VECTOR_PROVIDER_INTERSECTION");
        throw Crossing(provider.side.id,std::move(hits));
    }
}

static double furthest_corner(const Side& side,int face,Vec origin,Vec axis) {
    double bound=-INFINITY;
    for(int corner=0;corner<3;++corner) {
        const Vec point=side.own[side.faces[3*face+corner]];
        bound=std::max(bound,dot(axis,sub(point,origin)));
    }
    return bound;
}

// All three cover corners must clear the same plane to separate the two triangles.
static afs::Row clearance_bound(const Side& cover,const Layout& layout,int face,int vertex,
                                const Side& under,int provider,double clearance) {
    const Vec axis=mean_direction(cover,face);
    afs::Row row;
    row.face=face;
    row.provider=provider;
    row.lower=furthest_corner(under,provider,cover.own[vertex],axis)+clearance;
    std::map<int,double> terms;
    for(int c=0;c<3;++c)
        for(decltype(layout.sample_rows)::InnerIterator t(layout.sample_rows,3*vertex+c);t;++t)
            terms[t.col()]+=(&axis.x)[c]*t.value();
    for(auto [col,w]:terms)if(std::abs(w)>1e-15)row.terms.emplace_back(col,w);
    return row;
}

static void add_physical_rows(const Crossing& hit,const Side& cover,const Layout& layout,const std::vector<Provider>& providers,
                              const State& state,std::vector<afs::Row>& rows,std::atomic<bool>& cancel) {
    const auto it=std::find_if(providers.begin(),providers.end(),[&](const auto& p){return p.side.id==hit.provider;});
    require(it!=providers.end()&&it->material,"STACK_VECTOR_PROVIDER_INTERSECTION");
    for(auto [face,source]:hit.faces) {
        require(!cancel,"PAIR_CANCELLED");
        for(int k=0;k<3;++k)rows.push_back(clearance_bound(cover,layout,face,cover.faces[3*face+k],
            it->side,source,state.settings.clearance+4*afs::Options{}.tolerance));
        require(rows.size()<=size_t(state.bases.settings.limit),"STACK_CONSTRAINT_BUDGET");
    }
    rows=unique_support(std::move(rows));
}
}
