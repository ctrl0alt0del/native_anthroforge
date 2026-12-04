#include "api.hpp"
AF_ENTRY int af_attachment_execute(AF_ARGUMENTS) {
    if (slots < 0 || vertices < 0 || sources < 0 || pairs < 0 || pins < 0 ||
        reductions < 0 || waves < 0 || terms < 0) return 1;
    attachment::Data data{matrices, coordinates, surfaces, transforms, pair_rows, records,
        pin_rows, pin_records, groups, rest, inputs, contributions, status};
    for (int wave = 0; wave < waves; ++wave) {
        const int* begin = offsets + 3 * wave;
        const int* end = begin + 3;
        for (int row = begin[0]; row < end[0]; ++row) attachment::resolve_pair(data, row);
        for (int row = begin[1]; row < end[1]; ++row) attachment::resolve_pin(data, row);
        for (int row = begin[2]; row < end[2]; ++row) attachment::reduce_point(data, row);
    }
    return 0;
}
