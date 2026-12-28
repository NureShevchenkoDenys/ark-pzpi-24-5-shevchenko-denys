#include "thermal_model.h"

#include <algorithm>
#include <cmath>

namespace {

constexpr double kAmbientTemperature = 24.0;
constexpr double kHeaterPower = 20.0;         // Вт
constexpr double kHeatCapacity = 120.0;       // Дж/К
constexpr double kPassiveConductance = 0.3;   // Вт/К
constexpr double kForcedConductance = 2.2;    // Вт/К за повної швидкості
constexpr double kFanTimeConstant = 1.5;      // с
constexpr double kMaxFanRpm = 2400.0;
constexpr double kIdleCurrent = 0.02;         // А
constexpr double kFanCurrent = 0.33;          // А за повної швидкості
constexpr double kWaterVapourPressure = 1200.0;  // Па

// Тиск насиченої водяної пари за формулою Магнуса, Па.
double saturationPressure(double celsius) {
    return 611.2 * std::exp(17.62 * celsius / (243.12 + celsius));
}

}  // namespace

void SimulatedStand::advance(double seconds) {
    const double targetSpeed = isFanBlocked_ ? 0.0 : duty_;
    fanSpeed_ += (targetSpeed - fanSpeed_) * (1.0 - std::exp(-seconds / kFanTimeConstant));

    // Рівняння теплового балансу: C * dT/dt = P - G * (T - Tс).
    const double conductance = kPassiveConductance + kForcedConductance * fanSpeed_;
    const double heatFlow = kHeaterPower - conductance * (temperature_ - kAmbientTemperature);
    temperature_ += heatFlow / kHeatCapacity * seconds;
}

coolbench::SensorReading SimulatedStand::read() {
    coolbench::SensorReading reading;
    const double humidity = kWaterVapourPressure / saturationPressure(temperature_) * 100.0;
    // За законами подібності споживання вентилятора пропорційне кубу швидкості.
    const double current = kIdleCurrent + kFanCurrent * std::pow(fanSpeed_, 3.0);
    reading.temperature = static_cast<float>(temperature_ + noise(0.1));
    reading.humidity = static_cast<float>(humidity + noise(0.5));
    reading.current = static_cast<float>(std::max(0.0, current + noise(0.002)));
    reading.fanRpm = static_cast<uint32_t>(kMaxFanRpm * fanSpeed_);
    reading.isValid = !isSensorFaulty_;
    return reading;
}

double SimulatedStand::noise(double deviation) {
    return std::normal_distribution<double>(0.0, deviation)(generator_);
}
