#include "measurement_buffer.h"

#include <algorithm>

namespace coolbench {

void MeasurementBuffer::push(const Measurement& measurement) {
    items_[(head_ + size_) % kCapacity] = measurement;
    if (size_ < kCapacity) {
        ++size_;
        return;
    }
    // Повний буфер втрачає найдавніше вимірювання, бо новіші цінніші.
    head_ = (head_ + 1) % kCapacity;
    ++lostCount_;
}

std::vector<Measurement> MeasurementBuffer::peek(std::size_t maxCount) const {
    const std::size_t count = std::min(maxCount, size_);
    std::vector<Measurement> batch;
    batch.reserve(count);
    for (std::size_t index = 0; index < count; ++index) {
        batch.push_back(items_[(head_ + index) % kCapacity]);
    }
    return batch;
}

void MeasurementBuffer::discard(std::size_t count) {
    const std::size_t removed = std::min(count, size_);
    head_ = (head_ + removed) % kCapacity;
    size_ -= removed;
}

void MeasurementBuffer::clear() {
    head_ = 0;
    size_ = 0;
    lostCount_ = 0;
}

}  // namespace coolbench
