cmake_minimum_required(VERSION 3.25)
project(AnthroForgeAttachments VERSION 0.4.6 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
add_library(af_attachment_cpu SHARED cpu.cpp)
option(AF_ATTACHMENT_CUDA "Build the CUDA attachment executor" OFF)
if(AF_ATTACHMENT_CUDA)
    enable_language(CUDA)
    add_library(af_attachment_cuda SHARED cuda.cu)
    set_target_properties(af_attachment_cuda PROPERTIES
        CUDA_STANDARD 17 CUDA_ARCHITECTURES 89 CUDA_RUNTIME_LIBRARY Static)
    target_compile_options(af_attachment_cuda PRIVATE $<$<COMPILE_LANGUAGE:CUDA>:--fmad=false>)
endif()
set(AF_AVBD_SOURCE "" CACHE PATH "Extracted source from the qualified AVBD runtime archive")
if(AF_AVBD_SOURCE)
    add_executable(af_skeletal_audit skeletal_audit.cpp)
    target_include_directories(af_skeletal_audit PRIVATE
        "${AF_AVBD_SOURCE}/native/vendor"
        "${AF_AVBD_SOURCE}/tools/experiments/avbd_envelope"
        "${AF_AVBD_SOURCE}/build/dev/_deps/af_query_boost-src"
        "${AF_AVBD_SOURCE}/build/dev/_deps/af_query_cgal-src/include")
    target_compile_definitions(af_skeletal_audit PRIVATE CGAL_CORE_USE_BOOST_BACKEND
        CGAL_DISABLE_GMP CGAL_USE_CORE EIGEN_DONT_PARALLELIZE EIGEN_MPL2_ONLY NOMINMAX)
    if(MSVC)
        target_compile_options(af_skeletal_audit PRIVATE /bigobj /fp:precise)
    endif()
endif()
