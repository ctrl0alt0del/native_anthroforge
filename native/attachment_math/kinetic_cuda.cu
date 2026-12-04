#include "cuda_job.cuh"
#include "kinetic_contact.hpp"

namespace kinetic {
using attachment_cuda::Job;
using attachment_cuda::checked;
struct Device {
    const Vec* start;
    Vec* trial;
    const Pair* pairs;
    const int *offsets, *corners;
    Response* responses;
    int *status, guides, count;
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
    if (sum.count) d.trial[v] = d.trial[v] + sum.offset/sum.count;
}
Device upload(Job& job, Scene s, const std::vector<Pair>& pairs, const Incidence& rows) {
    return {job.upload(s.start,s.vertices),job.upload(s.end,s.vertices),
            job.upload(pairs.data(),pairs.size()),job.upload(rows.offsets.data(),rows.offsets.size()),
            job.upload(rows.corners.data(),rows.corners.size()),job.allocate<Response>(pairs.size()),
            job.allocate<int>(1),s.guides,int(pairs.size())};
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
bool constrain(Scene s, const std::vector<Pair>& pairs) {
    Incidence rows(pairs,s.guides);
    Job job;
    Device d = upload(job,s,pairs,rows);
    for (int k=0; k<128; ++k) {
        int status = iteration(job,d);
        if (status == 2) throw std::runtime_error("Kinetic contact has no initial separating plane");
        if (!status) {
            job.download(s.end,d.trial,s.guides);
            checked(cudaStreamSynchronize(job.stream));
            return k != 0;
        }
    }
    throw std::runtime_error("Kinetic contact projection did not converge");
}
}
