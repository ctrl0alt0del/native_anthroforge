// Optional first-sweep diagnostic. Launch in a fresh process per fixture.
__device__ int mirror_trace_finished=0;
__global__ void finish_mirror_trace() { mirror_trace_finished=1; }

__device__ inline double difference(const Real* a,const Real* b,int n) {
    double maximum_error=0;
    for(int i=0;i<n;++i) maximum_error=fmax(maximum_error,fabs(a[i]-b[i]));
    return maximum_error;
}

__device__ inline void log_term(int id,const char* label,Local a,Local b) {
    Local reflected; reflect_system(reflected,b);
    printf("AF_MIRROR_TERM %d %s %.16g %.16g\n",id,label,
           difference(a.g,reflected.g,3),difference(a.h,reflected.h,9));
}

__global__ void trace_mirror_terms(Data f,const MirrorRow* rows,int count) {
    int i=(blockIdx.x*blockDim.x+threadIdx.x)/32,lane=threadIdx.x%32;
    if (mirror_trace_finished || i>=count || rows[i].partner<0 || rows[i].partner==rows[i].original) return;
    auto d=proposal_device(f); auto row=rows[i];
    auto a=contact_system(d,row.original,lane),b=contact_system(d,row.partner,lane);
    reduce(a); reduce(b);
    if(lane) return;
    log_term(i,"contact",a,b);
    log_term(i,"material",convert(material(d,row.original)),convert(material(d,row.partner)));
    Terms left,right;
    bend_terms(d,row.original,left); bend_terms(d,row.partner,right);
    log_term(i,"bend",convert(left),convert(right));
}
