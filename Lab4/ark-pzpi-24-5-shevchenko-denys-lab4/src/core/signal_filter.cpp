#include "signal_filter.h"

#include <algorithm>

namespace coolbench {

SignalFilter::SignalFilter(float smoothing) : smoothing_(smoothing) {}

float SignalFilter::update(float value) {
    window_[position_] = value;
    position_ = (position_ + 1) % kWindowSize;
    const bool isFirst = count_ == 0;
    count_ = std::min(count_ + 1, kWindowSize);

    const float current = median();
    smoothed_ = isFirst ? current : smoothed_ + smoothing_ * (current - smoothed_);
    return smoothed_;
}

void SignalFilter::reset() {
    count_ = 0;
    position_ = 0;
}

float SignalFilter::median() const {
    auto sorted = window_;
    const auto end = sorted.begin() + static_cast<std::ptrdiff_t>(count_);
    std::sort(sorted.begin(), end);
    const std::size_t middle = count_ / 2;
    if (count_ % 2 == 1) {
        return sorted[middle];
    }
    return (sorted[middle - 1] + sorted[middle]) / 2.0F;
}

}  // namespace coolbench
