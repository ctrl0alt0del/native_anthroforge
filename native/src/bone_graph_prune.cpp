// Importance-ranked pruning of end branches and junction tidying for the graph stage.
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <cmath>

namespace af::bone_graph {
namespace {
Path reversed(const Path& path) { return Path(path.rbegin(),path.rend()); }

bool contains(const Path& path,int v) { return std::find(path.begin(),path.end(),v)!=path.end(); }

bool any_in(const Path& path,size_t count,const std::unordered_set<int>& set) {
    for(size_t i=0;i<count;++i) if(set.count(path[i])) return true;
    return false;
}

struct Candidate {
    Path path;
    double score=0;
    bool found=false;
};

// The least important prunable end branch. A pinned branch is never pruned, so it must not shorten
// its neighbour: if a junction joins a leaf, a pinned leaf that would have gone first and one inner
// chain, the leaf is scored as if it ran on through that chain.
class Ranking {
public:
    Ranking(const Graph& g,const std::vector<Path>& chains,const Rules& rules):g(g),rules(rules) {
        for(const Path& c:chains) {
            at_end[c.front()].push_back(&c);
            at_end[c.back()].push_back(&c);
            const bool e0=g.degree(c.front())==1,e1=g.degree(c.back())==1;
            if(e0==e1) continue; // Internal branch, loop or isolated path: never pruned.
            Path path=e0?c:reversed(c);
            const size_t body=path.size()-1;
            leaves.push_back({path,any_in(path,body,rules.protect),any_in(path,body,rules.suppress)});
        }
    }
    Candidate weakest() const {
        Candidate best;
        for(const Leaf& leaf:leaves) {
            if(leaf.pinned) continue;
            const double score=leaf.gone?-INFINITY:leaf_score(g,extended(leaf.path),rules.rank);
            if(!best.found||score<best.score) best={leaf.path,score,true};
        }
        return best;
    }
private:
    struct Leaf { Path path; bool pinned,gone; };
    bool leaf(const Path& c) const { return g.degree(c.front())==1||g.degree(c.back())==1; }
    bool pinned(const Path& c) const { return any_in(c,c.size(),rules.protect); }
    static bool mirrors(const Path& c,const Path& path) { // Elementwise, as in the prototype.
        if(c.size()!=path.size()) return false;
        for(size_t i=0;i<c.size();++i) if(c[i]!=path[i]&&c[i]!=path[path.size()-1-i]) return false;
        return true;
    }
    void neighbours(int j,const Path& path,std::vector<const Path*>& sib,std::vector<const Path*>& inner) const {
        const auto found=at_end.find(j);
        if(found==at_end.end()) return;
        for(const Path* c:found->second) {
            if(mirrors(*c,path)||c->front()==c->back()) continue;
            if(!leaf(*c)) inner.push_back(c); else if(pinned(*c)) sib.push_back(c);
        }
    }
    bool extend(Path& ext,Path& path) const {
        const int j=ext.back();
        if(g.degree(j)!=3) return false;
        std::vector<const Path*> sib,inner;
        neighbours(j,path,sib,inner);
        if(sib.size()!=1||inner.size()!=1) return false;
        const Path sp=g.degree(sib[0]->front())==1?*sib[0]:reversed(*sib[0]);
        if(leaf_score(g,sp,rules.rank)>leaf_score(g,ext,rules.rank)) return false;
        const Path ic=inner[0]->front()==j?*inner[0]:reversed(*inner[0]);
        if(contains(ext,ic.back())) return false;
        ext.insert(ext.end(),ic.begin()+1,ic.end());
        path=ic;
        return true;
    }
    Path extended(Path path) const {
        Path ext=path;
        for(int guard=0;guard<8&&extend(ext,path);++guard) {}
        return ext;
    }
    const Graph& g;
    const Rules& rules;
    std::unordered_map<int,std::vector<const Path*>> at_end;
    std::vector<Leaf> leaves;
};

Candidate weakest(const Graph& g,const std::vector<Path>& chains,const Rules& rules) {
    return Ranking(g,chains,rules).weakest();
}

void remove_leaf(Graph& g,const Path& path) {
    const int j=path.back();
    for(size_t i=0;i+1<path.size();++i) g.merge(j,path[i]);
}

bool marked(const Path& c,const Rules& rules) {
    if(c.size()>2) return std::any_of(c.begin()+1,c.end()-1,[&](int v) { return rules.collapse.count(v)>0; });
    return rules.collapse.count(c.front())&&rules.collapse.count(c.back());
}

bool tidy_once(Graph& g,const Rules& rules,bool marked_pass) {
    for(const Path& c:g.chains()) {
        const int a=c.front(),z=c.back();
        if(a==z||g.degree(a)<3||g.degree(z)<3) continue;
        const double r=std::max(g.nodes[a].r,g.nodes[z].r);
        if(!(marked_pass?marked(c,rules):g.length(c)<rules.tidy*r)) continue;
        const Point middle=skeleton::mul(skeleton::add(g.nodes[a].p,g.nodes[z].p),0.5);
        for(size_t i=1;i<c.size();++i) g.merge(a,c[i]);
        g.nodes[a].p=middle;
        g.nodes[a].r=r;
        return true;
    }
    return false;
}
}

double leaf_score(const Graph& g,const Path& path,Rank rank) {
    if(rank==Rank::Thickness) return g.length(path)/g.nodes[path.back()].r;
    double area=0;
    for(size_t i=0;i+1<path.size();++i) for(int c:g.nodes[path[i]].corr) area+=(*g.vertex_area)[c];
    return area/g.total_area*100;
}

Order prune_order(const Graph& prepared,const Rules& rules) {
    Graph g=prepared;
    Order order;
    order.start=int(g.chains().size());
    for(std::vector<Path> chains=g.chains();chains.size()>1;chains=g.chains()) {
        const Candidate best=weakest(g,chains,rules);
        if(!best.found) break;
        remove_leaf(g,best.path);
        order.steps.push_back({best.score,int(g.chains().size())});
    }
    while(order.forced<int(order.steps.size())&&order.steps[order.forced].score==-INFINITY) ++order.forced;
    order.max=order.forced?order.steps[order.forced-1].branches:order.start;
    order.min=order.steps.empty()?order.start:order.steps.back().branches;
    return order;
}

Skeleton build(const Graph& prepared,double threshold,const Rules& rules) {
    Graph g=prepared;
    for(;;) {
        const Candidate best=weakest(g,g.chains(),rules);
        if(!best.found||(best.score!=-INFINITY&&best.score>=threshold)) break;
        remove_leaf(g,best.path);
    }
    // Merge junctions joined by a short chain first, then the chains the user marked, so a marked
    // merge that moves a junction does not undo a tidy merge next to it.
    for(bool marked_pass:{false,true}) while(tidy_once(g,rules,marked_pass)) {}
    Skeleton s=branches(g,rules);
    move_rest(s,rules.moves);
    return s;
}
}
