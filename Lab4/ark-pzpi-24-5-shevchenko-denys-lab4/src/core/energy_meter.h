// Облік енергії, спожитої вентилятором.
#pragma once

namespace coolbench {

class EnergyMeter {
public:
    // Додає ділянку між двома вимірюваннями за методом трапецій.
    void update(float voltage, float current, float elapsedSeconds);
    void reset();

    float wattHours() const;

private:
    // Подвійна точність запобігає втраті малих доданків під час тривалої роботи.
    double wattSeconds_ = 0.0;
    float previousPower_ = 0.0F;
    bool hasPrevious_ = false;
};

}  // namespace coolbench
