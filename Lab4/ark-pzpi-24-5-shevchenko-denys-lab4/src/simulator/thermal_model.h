// Фізична модель вентиляційного стенда для перевірки клієнта без обладнання.
#pragma once

#include <random>

#include "../core/ports.h"

class SimulatedStand : public coolbench::StandHardware {
public:
    coolbench::SensorReading read() override;
    void setFanDuty(float percent) override { duty_ = percent / 100.0; }

    // Обчислює стан стенда через заданий проміжок часу.
    void advance(double seconds);
    void setInitialTemperature(double celsius) { temperature_ = celsius; }
    void setSensorFault(bool isFaulty) { isSensorFaulty_ = isFaulty; }
    void setFanBlocked(bool isBlocked) { isFanBlocked_ = isBlocked; }

private:
    double noise(double deviation);

    // Сталий початковий стан генератора робить випробування відтворюваними.
    std::mt19937 generator_{2026};
    double temperature_ = 50.0;
    double duty_ = 0.0;
    double fanSpeed_ = 0.0;
    bool isSensorFaulty_ = false;
    bool isFanBlocked_ = false;
};
