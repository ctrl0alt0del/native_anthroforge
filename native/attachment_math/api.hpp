#pragma once
#include "operations.hpp"
#ifdef _WIN32
#define AF_ENTRY extern "C" __declspec(dllexport)
#else
#define AF_ENTRY extern "C" __attribute__((visibility("default")))
#endif
#define AF_ARGUMENTS int slots, int vertices, int sources, int pairs, int pins, int reductions, \
    int waves, int terms, double* matrices, const double* coordinates, const int* surfaces, \
    const double* transforms, const int* pair_rows, const double* records, const int* pin_rows, \
    const double* pin_records, const int* groups, const double* rest, const int* offsets, \
    const int* inputs, const double* contributions, int* status
#define AF_VALUES slots, vertices, sources, pairs, pins, reductions, waves, terms, matrices, \
    coordinates, surfaces, transforms, pair_rows, records, pin_rows, pin_records, groups, \
    rest, offsets, inputs, contributions, status
AF_ENTRY int af_attachment_abi() { return 5; }
