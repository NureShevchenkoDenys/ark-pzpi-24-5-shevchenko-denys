// Кільцевий буфер вимірювань на випадок утрати зв'язку.
#pragma once

#include <array>
#include <cstddef>
#include <vector>

#include "settings.h"

namespace coolbench {

class MeasurementBuffer {
public:
    // За інтервалу 5 с буфера вистачає на 50 хвилин автономної роботи.
    static constexpr std::size_t kCapacity = 600;

    void push(const Measurement& measurement);
    std::vector<Measurement> peek(std::size_t maxCount) const;
    void discard(std::size_t count);
    void clear();

    std::size_t size() const { return size_; }
    std::size_t lostCount() const { return lostCount_; }

private:
    std::array<Measurement, kCapacity> items_{};
    std::size_t head_ = 0;
    std::size_t size_ = 0;
    std::size_t lostCount_ = 0;
};

}  // namespace coolbench
