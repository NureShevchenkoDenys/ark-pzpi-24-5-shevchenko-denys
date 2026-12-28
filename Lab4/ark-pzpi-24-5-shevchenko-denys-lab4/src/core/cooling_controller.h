// Регулятор вентилятора з локальними захисними обмеженнями.
#pragma once

#include "settings.h"

namespace coolbench {

class CoolingController {
public:
    void configure(const ControlProfile& profile, float maxTemperature);

    // Повертає потужність обдуву у відсотках для нового показника температури.
    float update(float temperature, float elapsedSeconds);

    // Безпечний режим за відсутності достовірних даних датчика.
    float failSafeDuty() const;

private:
    float hysteresisDuty(float temperature);
    float pidDuty(float temperature, float elapsedSeconds);
    void resetState();

    ControlProfile profile_;
    float maxTemperature_ = 60.0F;
    float integral_ = 0.0F;
    float previousTemperature_ = 0.0F;
    bool hasPrevious_ = false;
    bool isFanOn_ = false;
};

}  // namespace coolbench
