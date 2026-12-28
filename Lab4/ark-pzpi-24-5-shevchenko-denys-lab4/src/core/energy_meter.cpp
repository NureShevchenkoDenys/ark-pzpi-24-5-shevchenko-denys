#include "energy_meter.h"

namespace coolbench {

namespace {

constexpr double kSecondsPerHour = 3600.0;

}  // namespace

void EnergyMeter::update(float voltage, float current, float elapsedSeconds) {
    const float power = voltage * current;
    if (hasPrevious_ && elapsedSeconds > 0.0F) {
        wattSeconds_ += (previousPower_ + power) / 2.0 * elapsedSeconds;
    }
    previousPower_ = power;
    hasPrevious_ = true;
}

void EnergyMeter::reset() {
    wattSeconds_ = 0.0;
    previousPower_ = 0.0F;
    hasPrevious_ = false;
}

float EnergyMeter::wattHours() const {
    return static_cast<float>(wattSeconds_ / kSecondsPerHour);
}

}  // namespace coolbench
