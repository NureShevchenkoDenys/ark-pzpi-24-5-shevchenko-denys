// Фільтрація сигналів датчиків.
#pragma once

#include <array>
#include <cstddef>

namespace coolbench {

// Поєднує медіанний фільтр, що вилучає поодинокі викиди,
// та експоненційне згладжування, що зменшує шум.
class SignalFilter {
public:
    explicit SignalFilter(float smoothing = 0.4F);

    float update(float value);
    void reset();

private:
    static constexpr std::size_t kWindowSize = 5;

    float median() const;

    std::array<float, kWindowSize> window_{};
    std::size_t count_ = 0;
    std::size_t position_ = 0;
    float smoothing_;
    float smoothed_ = 0.0F;
};

}  // namespace coolbench
