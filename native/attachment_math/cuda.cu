#include <cuda_runtime.h>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <cstring>
#include "api.hpp"
namespace {
thread_local std::string error;
void checked(cudaError_t result) {
    if (result != cudaSuccess) throw std::runtime_error(cudaGetErrorString(result));
}
struct Buffer {
    void* pointer = nullptr;
    explicit Buffer(size_t bytes) { checked(cudaMalloc(&pointer, bytes ? bytes : 1)); }
    ~Buffer() { cudaFree(pointer); }
    Buffer(const Buffer&) = delete;
    Buffer& operator=(const Buffer&) = delete;
};
struct Job {
    cudaStream_t stream = nullptr;
    std::vector<std::unique_ptr<Buffer>> buffers;
    Job() { checked(cudaStreamCreateWithFlags(&stream, cudaStreamNonBlocking)); }
    ~Job() {
        cudaStreamSynchronize(stream);
        buffers.clear();
        cudaStreamDestroy(stream);
    }
    template<class T> T* upload(const T* source, size_t count) {
        buffers.push_back(std::make_unique<Buffer>(sizeof(T) * count));
        T* target = static_cast<T*>(buffers.back()->pointer);
        if (count) checked(cudaMemcpyAsync(target, source, sizeof(T) * count, cudaMemcpyHostToDevice, stream));
        return target;
    }
    template<class T> void download(T* target, const T* source, size_t count) {
        if (count) checked(cudaMemcpyAsync(target, source, sizeof(T) * count, cudaMemcpyDeviceToHost, stream));
    }
};
enum class Batch { Pair, Pin, Reduction };
template<Batch batch> __global__ void wave(attachment::Data data, int first, int last) {
    const int row = first + int(blockIdx.x * blockDim.x + threadIdx.x);
    if (row >= last) return;
    if constexpr (batch == Batch::Pair) attachment::resolve_pair(data, row);
    if constexpr (batch == Batch::Pin) attachment::resolve_pin(data, row);
    if constexpr (batch == Batch::Reduction) attachment::reduce_point(data, row);
}
template<Batch batch> void launch_batch(Job& job, const attachment::Data& data, int first, int end) {
    if (first == end) return;
    wave<batch><<<(end - first + 127) / 128, 128, 0, job.stream>>>(data, first, end);
    checked(cudaGetLastError());
}
void launch(Job& job, const attachment::Data& data, int waves, const int* offsets) {
    for (int i = 0; i < waves; ++i) {
        const int* begin = offsets + 3 * i;
        const int* end = begin + 3;
        launch_batch<Batch::Pair>(job, data, begin[0], end[0]);
        launch_batch<Batch::Pin>(job, data, begin[1], end[1]);
        launch_batch<Batch::Reduction>(job, data, begin[2], end[2]);
    }
}
attachment::Data upload(Job& job, AF_ARGUMENTS) {
    return {job.upload(matrices, size_t(slots) * 16),
        job.upload(coordinates, size_t(vertices) * 3), job.upload(surfaces, size_t(sources) * 3),
        job.upload(transforms, size_t(sources) * 32), job.upload(pair_rows, size_t(pairs) * 5),
        job.upload(records, size_t(pairs) * 28), job.upload(pin_rows, size_t(pins) * 3),
        job.upload(pin_records, size_t(pins) * 6), job.upload(groups, size_t(reductions) * 3),
        job.upload(rest, size_t(reductions) * 3), job.upload(inputs, terms),
        job.upload(contributions, size_t(terms) * 4), job.upload(status, slots)};
}
void run(AF_ARGUMENTS) {
    Job job;
    attachment::Data data = upload(job, AF_VALUES);
    launch(job, data, waves, offsets);
    job.download(matrices, data.matrices, size_t(slots) * 16);
    job.download(status, data.status, slots);
    checked(cudaStreamSynchronize(job.stream));
}
struct Resident {
    Job job;
    attachment::Data data;
    int slots, vertices, sources;
    std::vector<int> offsets;
    std::vector<double> coordinates, transforms;
    explicit Resident(AF_ARGUMENTS) : data(upload(job, AF_VALUES)),
        slots(slots), vertices(vertices), sources(sources),
        offsets(offsets, offsets + 3 * (waves + 1)), coordinates(coordinates, coordinates + vertices * 3),
        transforms(transforms, transforms + sources * 32) {
        checked(cudaStreamSynchronize(job.stream));
    }
    void replace(void* target, const void* source, size_t bytes) {
        if (bytes) checked(cudaMemcpyAsync(target, source, bytes, cudaMemcpyHostToDevice, job.stream));
    }
    void refresh(const double* target, const double* source, std::vector<double>& previous) {
        const auto bytes = previous.size() * sizeof(double);
        if (!bytes || std::memcmp(previous.data(), source, bytes) == 0) return;
        replace(const_cast<double*>(target), source, bytes);
        std::memcpy(previous.data(), source, bytes);
    }
    void evaluate(double* matrices, const double* points, const double* frames, int* status) {
        replace(data.matrices, matrices, size_t(slots) * 16 * sizeof(double));
        replace(data.status, status, size_t(slots) * sizeof(int));
        refresh(data.vertices, points, coordinates);
        refresh(data.transforms, frames, transforms);
        launch(job, data, int(offsets.size() / 3) - 1, offsets.data());
        job.download(matrices, data.matrices, size_t(slots) * 16);
        job.download(status, data.status, slots);
        checked(cudaStreamSynchronize(job.stream));
    }
};
}
AF_ENTRY const char* af_attachment_error() { return error.c_str(); }
AF_ENTRY void* af_attachment_prepare(AF_ARGUMENTS) {
    try {
        return new Resident(AF_VALUES);
    } catch (const std::exception& failure) {
        error = failure.what();
        return nullptr;
    }
}
AF_ENTRY void af_attachment_release(void* plan) { delete static_cast<Resident*>(plan); }
AF_ENTRY int af_attachment_evaluate(void* plan, double* matrices, const double* coordinates,
                                    const double* transforms, int* status) {
    try {
        static_cast<Resident*>(plan)->evaluate(matrices, coordinates, transforms, status);
        error.clear();
        return 0;
    } catch (const std::exception& failure) {
        cudaStreamSynchronize(static_cast<Resident*>(plan)->job.stream);
        error = failure.what();
        return 1;
    }
}
AF_ENTRY int af_attachment_execute(AF_ARGUMENTS) {
    if (slots < 0 || vertices < 0 || sources < 0 || pairs < 0 || pins < 0 || reductions < 0 || waves < 0 || terms < 0) return 1;
    try {
        run(AF_VALUES);
        error.clear();
        return 0;
    } catch (const std::exception& failure) {
        error = failure.what();
        return 1;
    }
}
