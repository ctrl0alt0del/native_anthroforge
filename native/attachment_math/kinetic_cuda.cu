#include <algorithm>
#include "cuda_job.cuh"
#include "kinetic_contact.hpp"

namespace kinetic {
using attachment_cuda::Job;
using attachment_cuda::checked;
size_t pair_limit(Scene scene) {
    size_t available, total;
    checked(cudaMemGetInfo(&available, &total));
    size_t budget = std::min(max_workspace, available / 2);
    size_t fixed = 2 * sizeof(Vec) * scene.vertices + 2 * sizeof(int);
    fixed += (sizeof(Vec) + sizeof(double) + sizeof(int)) * scene.guides;
    return budget > fixed ? (budget - fixed) / pair_bytes : 0;
}

struct Device {
    const Vec* start;
    Vec* trial;
    const Pair* pairs;
    const int *offsets, *corners;
    Response* responses;
    int *status, guides, count;
    Correction correction;
};
__global__ void contacts(Device d) {
    int i = blockIdx.x*blockDim.x+threadIdx.x;
    if (i >= d.count) return;
    Response r = project(d.pairs[i],d.start,d.trial,d.guides);
    d.responses[i] = r;
    if (r.status) atomicMax(d.status,r.status);
}
// Fixed gather order makes simultaneous contacts reproducible on return to a pose.
__global__ void move(Device d) {
    int v = blockIdx.x*blockDim.x+threadIdx.x;
    if (v >= d.guides) return;
    Delta sum{};
    for (int i=d.offsets[v]; i<d.offsets[v+1]; ++i) {
        int c = d.corners[i];
        auto delta = d.responses[c/4].corners[c%4];
        add(sum,delta.offset,delta.count);
    }
    if (!sum.count) return;
    d.trial[v] = d.trial[v] + sum.offset/sum.count;
    d.correction.observe(v,d.trial[v]);
}
Device upload(Job& job, Scene s, const std::vector<Pair>& pairs, const Incidence& rows, Correction correction) {
    return {job.upload(s.start,s.vertices),job.upload(s.end,s.vertices),
            job.upload(pairs.data(),pairs.size()),job.upload(rows.offsets.data(),rows.offsets.size()),
            job.upload(rows.corners.data(),rows.corners.size()),job.allocate<Response>(pairs.size()),
            job.allocate<int>(1),s.guides,int(pairs.size()),
            {job.upload(correction.original,s.guides),job.upload(correction.peak,s.guides)}};
}
int iteration(Job& job, Device d) {
    checked(cudaMemsetAsync(d.status,0,sizeof(int),job.stream));
    contacts<<<(d.count+127)/128,128,0,job.stream>>>(d);
    checked(cudaGetLastError());
    move<<<(d.guides+127)/128,128,0,job.stream>>>(d);
    checked(cudaGetLastError());
    int result;
    job.download(&result,d.status,1);
    checked(cudaStreamSynchronize(job.stream));
    return result;
}
Result project_contacts(Scene scene, Job& job, Device d) {
    for (int k=0; k<128; ++k) {
        scene.check();
        int status = iteration(job,d);
        if (status == 2) return Result::NoPlane;
        if (!status) return k ? Result::Corrected : Result::Stable;
    }
    return Result::Exhausted;
}

Result constrain(Scene s, const std::vector<Pair>& pairs, Correction correction) {
    Incidence rows(pairs,s.guides);
    Job job;
    Device d = upload(job,s,pairs,rows,correction);
    auto result = project_contacts(s,job,d);
    job.download(correction.peak,d.correction.peak,s.guides);
    if (result == Result::Corrected) job.download(s.end,d.trial,s.guides);
    checked(cudaStreamSynchronize(job.stream));
    return result;
}
}
