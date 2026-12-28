#include "cooling_controller.h"

#include <algorithm>

namespace coolbench {

namespace {

constexpr float kFullDuty = 100.0F;

float clamp(float value, float low, float high) {
    return std::max(low, std::min(value, high));
}

}  // namespace

void CoolingController::configure(const ControlProfile& profile, float maxTemperature) {
    profile_ = profile;
    maxTemperature_ = maxTemperature;
    resetState();
}

float CoolingController::update(float temperature, float elapsedSeconds) {
    // Захист від перегрівання діє незалежно від профілю та зв'язку із сервером.
    if (temperature >= maxTemperature_) {
        return failSafeDuty();
    }
    switch (profile_.mode) {
        case ControlMode::Hysteresis:
            return hysteresisDuty(temperature);
        case ControlMode::Pid:
            return pidDuty(temperature, elapsedSeconds);
        case ControlMode::Fixed:
        default:
            return clamp(profile_.fixedDuty, profile_.minDuty, profile_.maxDuty);
    }
}

float CoolingController::failSafeDuty() const {
    return kFullDuty;
}

float CoolingController::hysteresisDuty(float temperature) {
    if (temperature > profile_.targetTemperature + profile_.hysteresis) {
        isFanOn_ = true;
    } else if (temperature < profile_.targetTemperature - profile_.hysteresis) {
        isFanOn_ = false;
    }
    return isFanOn_ ? profile_.maxDuty : profile_.minDuty;
}

float CoolingController::pidDuty(float temperature, float elapsedSeconds) {
    // Для охолодження додатна похибка означає, що повітря тепліше за ціль.
    const float error = temperature - profile_.targetTemperature;
    float slope = 0.0F;
    if (hasPrevious_ && elapsedSeconds > 0.0F) {
        // Похідна температури, а не похибки, не реагує стрибком на зміну цілі.
        slope = (temperature - previousTemperature_) / elapsedSeconds;
    }
    previousTemperature_ = temperature;
    hasPrevious_ = true;

    const float integral = integral_ + profile_.ki * error * elapsedSeconds;
    const float output = profile_.kp * error + integral + profile_.kd * slope;
    const float limited = clamp(output, profile_.minDuty, profile_.maxDuty);

    // Інтеграл накопичується, лише якщо це не поглиблює насичення виходу.
    const bool growsAboveLimit = output > limited && error > 0.0F;
    const bool growsBelowLimit = output < limited && error < 0.0F;
    if (!growsAboveLimit && !growsBelowLimit) {
        integral_ = integral;
    }
    return limited;
}

void CoolingController::resetState() {
    integral_ = 0.0F;
    previousTemperature_ = 0.0F;
    hasPrevious_ = false;
    isFanOn_ = false;
}

}  // namespace coolbench
