#pragma once
#include "contact_batch_kernels.cuh"
#include "cuda_memory.cuh"

namespace afcuda::fast {
struct ShellTravel {
    double total;
    unsigned long long step;
};

struct CandidateBounds {
    ShellTravel* travel;
    Vec* previous;
    double* expiry;
};

__device__ inline double max_component(Vec p) {
    return fmax(fabs(p.x),fmax(fabs(p.y),fabs(p.z)));
}

__global__ void measure_shell_motion(Device d,CandidateBounds bounds,bool first) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    double change=0;
    if(i<d.shell) {
        Vec p=d.old[i];
        if(!first) change=max_component(p-bounds.previous[i]);
        if(!isfinite(p.x+p.y+p.z)||max_component(p)>1e4) change=1e20;
        bounds.previous[i]=p;
    }
    for(int k=16;k;k/=2) change=fmax(change,__shfl_down_sync(0xffffffff,change,k));
    if(!(threadIdx.x%32))
        atomicMax(&bounds.travel->step,static_cast<unsigned long long>(__double_as_longlong(change)));
}

__global__ void advance_shell_travel(ShellTravel* travel) {
    // Each box coordinate changes by at most step. Round sqrt(3) up.
    travel->total+=1.733*__longlong_as_double(travel->step)+1e-10;
    travel->step=0;
}

__device__ inline double relative_travel(Query q,int shell,double distance) {
    // build_queries places the shell face tree first and sets minimum for self edges.
    bool self=q.first<shell && (q.root==0 || q.minimum>=0);
    return self ? 2*distance : distance;
}

__global__ void certified_candidates(Data f,CandidateBounds bounds) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=f.d.query_count || *f.d.error) return;
    Query q=f.d.queries[i];
    if(f.d.sack_control && q.stage>f.d.sack_control->stage) return;
    double travel=relative_travel(q,f.d.shell,bounds.travel->total);
    if(travel>1e4) {
        candidate_query(f,i);
        return;
    }
    if(bounds.expiry[i]>travel+query_radius(f.d.radius)+1e-9) return;
    bounds.expiry[i]=travel+sqrt(candidate_query(f,i));
}

// The page is already reserved for spills. Resident searches can borrow it until
// the next page access. All kernels, exports and imports use the same stream.
class ContactPage {
    Buffer<ContactRecord> storage;
    bool active=false;
    size_t searches=0;

    static size_t required(Device d) {
        return sizeof(ShellTravel)+sizeof(Vec)*d.shell+sizeof(double)*d.query_count;
    }

    CandidateBounds view(Device d) {
        static_assert(sizeof(ShellTravel)%alignof(Vec)==0 && sizeof(Vec)%alignof(double)==0);
        auto* travel=reinterpret_cast<ShellTravel*>(storage.data);
        auto* previous=reinterpret_cast<Vec*>(travel+1);
        return {travel,previous,reinterpret_cast<double*>(previous+d.shell)};
    }

public:
    explicit ContactPage(Memory& memory):storage(memory) {}
    void resize(size_t count) {
        active=false;
        storage.resize(count);
    }

    ContactRecord* records() {
        active=false;
        return storage.data;
    }

    size_t certificate_refreshes() const { return searches; }

    bool search(Data f,bool resident,cudaStream_t stream) {
        if(!resident || f.d.node_stages || f.d.shell<=0 || f.d.query_count<=0) return false;
        if(required(f.d)>storage.capacity*sizeof(ContactRecord)) return false;
        auto bounds=view(f.d);
        if(!active) check(cudaMemsetAsync(storage.data,0,required(f.d),stream));
        measure_shell_motion<<<blocks(f.d.shell),128,0,stream>>>(f.d,bounds,!active);
        advance_shell_travel<<<1,1,0,stream>>>(bounds.travel);
        certified_candidates<<<blocks(f.d.query_count),128,0,stream>>>(f,bounds);
        active=true;
        ++searches;
        return true;
    }
};
}
