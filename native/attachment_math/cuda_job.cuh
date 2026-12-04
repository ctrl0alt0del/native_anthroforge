#pragma once
#include <cuda_runtime.h>
#include <memory>
#include <stdexcept>
#include <vector>
namespace attachment_cuda {
inline void checked(cudaError_t result) {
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
    template<class T> T* allocate(size_t count) {
        buffers.push_back(std::make_unique<Buffer>(sizeof(T) * count));
        return static_cast<T*>(buffers.back()->pointer);
    }
    template<class T> T* upload(const T* source, size_t count) {
        T* target = allocate<T>(count);
        if (count) checked(cudaMemcpyAsync(target, source, sizeof(T) * count, cudaMemcpyHostToDevice, stream));
        return target;
    }
    template<class T> void download(T* target, const T* source, size_t count) {
        if (count) checked(cudaMemcpyAsync(target, source, sizeof(T) * count, cudaMemcpyDeviceToHost, stream));
    }
};
}
